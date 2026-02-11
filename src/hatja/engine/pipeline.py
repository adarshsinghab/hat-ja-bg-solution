from __future__ import annotations

from pathlib import Path
from typing import Callable
import sys

import numpy as np
import cv2
from PIL import Image

from hatja.engine.u2net_onnx import U2Net


def _assets_dir() -> Path:
    # PyInstaller runtime
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / "hatja" / "assets"
    # Dev runtime
    return Path(__file__).resolve().parent.parent / "assets"


def _read_bgr(path: Path) -> np.ndarray | None:
    data = np.fromfile(str(path), dtype=np.uint8)
    img = cv2.imdecode(data, cv2.IMREAD_COLOR)
    return img


def _save_rgba_png(path: Path, rgb: np.ndarray, alpha: np.ndarray) -> None:
    rgba = np.dstack([rgb, alpha])
    img = Image.fromarray(rgba, mode="RGBA")
    img.save(path, format="PNG", optimize=True)


def _save_solid_jpg(path: Path, rgb: np.ndarray, alpha: np.ndarray, hex_color: str) -> None:
    rgba = np.dstack([rgb, alpha])
    fg = Image.fromarray(rgba, mode="RGBA")
    bg = Image.new("RGBA", fg.size, hex_color)
    comp = Image.alpha_composite(bg, fg).convert("RGB")
    comp.save(path, format="JPEG", quality=95, optimize=True)


def _smooth_alpha(alpha: np.ndarray, alpha_smooth: int) -> np.ndarray:
    if alpha_smooth <= 0:
        return alpha

    sigma = 0.35 * float(alpha_smooth)
    a = alpha.astype(np.float32)

    # Only smooth edge band, not solid foreground
    edge = ((alpha > 5) & (alpha < 250)).astype(np.uint8) * 255
    edge = cv2.GaussianBlur(edge, (0, 0), 1.0)
    w = (edge.astype(np.float32) / 255.0)  # 0..1

    sm = cv2.GaussianBlur(a, (0, 0), sigma)
    out = a * (1.0 - w) + sm * w
    return np.clip(out, 0, 255).astype(np.uint8)


def _feather_alpha(alpha: np.ndarray, feather_px: int) -> np.ndarray:
    """
    feather_px: 0..6
    Feather by slightly blurring and re-normalizing edge band.
    """
    if feather_px <= 0:
        return alpha

    sigma = max(0.6, float(feather_px) * 0.6)
    a = cv2.GaussianBlur(alpha, (0, 0), sigma)

    # Slight contrast so feather doesn't look washed
    af = a.astype(np.float32) / 255.0
    af = np.clip((af - 0.01) / (1.0 - 0.01), 0.0, 1.0)
    return (af * 255).astype(np.uint8)


def _morph_cleanup(alpha: np.ndarray, quality_mode: str) -> np.ndarray:
    """
    Removes tiny noise + fills pinholes.
    """
    if "Fast" in quality_mode:
        k = 3
        it = 1
    elif "High" in quality_mode:
        k = 5
        it = 1
    else:
        k = 7
        it = 2

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    a = cv2.morphologyEx(alpha, cv2.MORPH_OPEN, kernel, iterations=it)
    a = cv2.morphologyEx(a, cv2.MORPH_CLOSE, kernel, iterations=it)
    return a

def _dehalo_decontaminate(bgr: np.ndarray, alpha: np.ndarray, strength: float = 1.25) -> np.ndarray:
    """
    PRO edge decontamination:
    - estimates background via inpaint
    - unmixes foreground color in edge band
    - removes halos by cleaning RGB of near-transparent pixels
    """
    img = bgr.astype(np.float32)
    a = alpha.astype(np.float32) / 255.0
    a3 = np.dstack([a, a, a])
    eps = 1e-6

    # 1) Estimate background behind subject (where alpha is low)
    bg_mask = (alpha < 20).astype(np.uint8) * 255
    bg_est = cv2.inpaint(bgr, bg_mask, 3, cv2.INPAINT_TELEA).astype(np.float32)

    # 2) Define edge band (where halos happen)
    edge = ((alpha > 5) & (alpha < 250)).astype(np.uint8)
    edge = cv2.dilate(edge, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)), 1).astype(bool)

    # 3) Unmix foreground (core formula)
    fg = (img - (1.0 - a3) * bg_est) / np.maximum(a3, eps)
    fg = np.clip(fg, 0.0, 255.0)

    # Blend only on edge band (keep original inside solid foreground)
    out = img.copy()
    out[edge] = (strength * fg[edge] + (1.0 - strength) * img[edge])

    # 4) DEF RINGE: fix RGB in near-transparent pixels so PNG can't halo
    # If alpha is tiny, RGB should not carry old background.
    # Set RGB to bg_est where alpha ~ 0, and to fg where alpha is small but >0
    very_low = (alpha <= 2)
    low = (alpha > 2) & (alpha < 35)

    out[very_low] = bg_est[very_low]  # safe (alpha ~0 anyway)
    out[low] = fg[low]               # removes background spill around hair

    # 5) Light edge smoothing to avoid ringing artifacts
    blur = cv2.GaussianBlur(out.astype(np.uint8), (0, 0), 0.6).astype(np.float32)
    out[edge] = 0.8 * out[edge] + 0.2 * blur[edge]

    return out.astype(np.uint8)


def _pick_model(assets: Path, quality_mode: str) -> tuple[Path, int, str]:
    """
    Returns (model_path, input_size, label)
    """
    u2_path = assets / "models" / "u2net.onnx"
    rmbg_path = assets / "models" / "rmbg14.onnx"

    if "Ultra" in quality_mode:
        if rmbg_path.exists():
            return rmbg_path, 1024, "Ultra"
        # Fallback if RMBG missing
        return u2_path, 512, "High (fallback)"
    if "High" in quality_mode:
        return u2_path, 512, "High"
    return u2_path, 320, "Fast"
    print("MODEL USED =", model_path, "SIZE =", input_size, "MODE =", label)


def process_batch(
    image_paths: list[Path],
    out_dir: Path,
    transparent: bool,
    hex_color: str,
    quality_mode: str,
    enable_dehalo: bool,
    feather_px: int,
    alpha_smooth: int,
    on_progress: Callable[[str], None] | None = None
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)

    assets = _assets_dir()
    model_path, input_size, label = _pick_model(assets, quality_mode)

    net = U2Net(model_path, input_size=input_size)

    for p in image_paths:
        bgr = _read_bgr(p)
        if bgr is None:
            if on_progress:
                on_progress(f"Skipped (read fail): {p.name}")
            continue

        # 1) Alpha from model
        alpha = net.alpha_mask(bgr)

        # 2) Clean alpha
        alpha = _morph_cleanup(alpha, quality_mode)
        alpha = _smooth_alpha(alpha, alpha_smooth)
        alpha = _feather_alpha(alpha, feather_px)

        # 3) Dehalo (fix fringe)
        bgr_clean = bgr
        if enable_dehalo:
            # stronger for Ultra, normal for others
            strength = 1.15 if "Ultra" in quality_mode else 1.0
            bgr_clean = _dehalo_decontaminate(bgr, alpha, strength=strength)

        # 4) Output
        rgb = cv2.cvtColor(bgr_clean, cv2.COLOR_BGR2RGB)

        if transparent:
            out_path = (out_dir / p.stem).with_suffix(".png")
            _save_rgba_png(out_path, rgb, alpha)
        else:
            out_path = (out_dir / p.stem).with_suffix(".jpg")
            _save_solid_jpg(out_path, rgb, alpha, hex_color)

        if on_progress:
            on_progress(f"{p.name} • {label}")
