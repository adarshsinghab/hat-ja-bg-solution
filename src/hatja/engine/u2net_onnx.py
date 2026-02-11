from __future__ import annotations

from pathlib import Path
import numpy as np
import cv2
import onnxruntime as ort


class U2Net:
    def __init__(self, model_path: Path, input_size: int = 320):
        if not model_path.exists():
            raise FileNotFoundError(f"Model not found: {model_path}")

        self.input_size = int(input_size)

        sess_opts = ort.SessionOptions()
        sess_opts.intra_op_num_threads = 4
        sess_opts.inter_op_num_threads = 1
        sess_opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL

        self.sess = ort.InferenceSession(
            str(model_path),
            sess_options=sess_opts,
            providers=["CPUExecutionProvider"]
        )
        self.input_name = self.sess.get_inputs()[0].name

    def _preprocess(self, bgr: np.ndarray):
        size = self.input_size
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)

        h, w = rgb.shape[:2]
        scale = size / max(h, w)
        nh, nw = int(h * scale), int(w * scale)
        resized = cv2.resize(rgb, (nw, nh), interpolation=cv2.INTER_AREA)

        canvas = np.zeros((size, size, 3), dtype=np.uint8)
        top = (size - nh) // 2
        left = (size - nw) // 2
        canvas[top:top + nh, left:left + nw] = resized

        x = canvas.astype(np.float32) / 255.0
        mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
        std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
        x = (x - mean) / std
        x = np.transpose(x, (2, 0, 1))[None, ...]  # NCHW
        return x, (h, w, top, left, nh, nw)

    def _postprocess(self, pred: np.ndarray, meta) -> np.ndarray:
        if pred.ndim == 4:
            pred = pred[0, 0]
        elif pred.ndim == 3:
            pred = pred[0]
        else:
            raise ValueError(f"Unexpected pred shape: {pred.shape}")

        pmin, pmax = float(pred.min()), float(pred.max())
        if (pmax - pmin) < 1e-6:
            mask = np.zeros_like(pred, dtype=np.float32)
        else:
            mask = (pred - pmin) / (pmax - pmin)

        h, w, top, left, nh, nw = meta
        mask = mask[top:top + nh, left:left + nw]
        mask = cv2.resize(mask, (w, h), interpolation=cv2.INTER_LINEAR)

        # mild contrast to help fine edges
        mask = np.clip(mask * 1.10, 0.0, 1.0)
        return (mask * 255.0).astype(np.uint8)

    def alpha_mask(self, bgr: np.ndarray) -> np.ndarray:
        x, meta = self._preprocess(bgr)
        outs = self.sess.run(None, {self.input_name: x})
        pred = outs[0]
        return self._postprocess(pred, meta)
