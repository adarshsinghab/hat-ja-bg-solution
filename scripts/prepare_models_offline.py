import os
import shutil
from pathlib import Path

def find_model_files() -> list[Path]:
    """
    Look for common rembg/u2net model locations on Windows and return .onnx files.
    """
    home = Path.home()

    candidates = [
        home / ".u2net",
        home / ".cache" / "rembg",
        home / ".cache" / "u2net",
        home / "AppData" / "Roaming" / "u2net",
        home / "AppData" / "Local" / "u2net",
        home / "AppData" / "Local" / "rembg",
        home / "AppData" / "Roaming" / "rembg",
    ]

    found = []
    for d in candidates:
        if d.exists():
            found += list(d.rglob("*.onnx"))
    # De-dupe
    uniq = []
    seen = set()
    for f in found:
        k = str(f).lower()
        if k not in seen:
            seen.add(k)
            uniq.append(f)
    return uniq

def main():
    # IMPORTANT: trigger model download (one time) on THIS build machine
    # Requires internet only once.
    from rembg import new_session

    print("Triggering model download via rembg.new_session('u2net') ...")
    # Force CPU model init
    new_session("u2net", providers=["CPUExecutionProvider"])

    print("Searching for downloaded .onnx models...")
    models = find_model_files()
    for m in models:
        print("FOUND:", m)

    if not models:
        raise SystemExit("No .onnx models found. Model download likely failed.")

    # Copy best match (prefer u2net*.onnx)
    preferred = [m for m in models if "u2net" in m.name.lower()]
    pick = preferred[0] if preferred else models[0]

    project_root = Path(__file__).resolve().parent.parent
    dest_dir = project_root / "src" / "hatja" / "assets" / "models"
    dest_dir.mkdir(parents=True, exist_ok=True)

    dest_path = dest_dir / pick.name
    shutil.copy2(pick, dest_path)

    print("\n✅ Copied model to:")
    print(dest_path)
    print("\nNow rebuild portable EXE. This makes FIRST RUN offline.")

if __name__ == "__main__":
    main()
