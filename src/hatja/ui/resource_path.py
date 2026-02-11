import sys
from pathlib import Path

def rpath(rel: str) -> Path:
    """
    rel examples:
      "hatja/ui/theme.qss"
      "hatja/assets/qr.png"
    """
    # PyInstaller runtime
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / rel

    # Dev runtime:
    # file is: <project>/src/hatja/ui/resource_path.py
    # parents[0]=ui, parents[1]=hatja, parents[2]=src, parents[3]=project root
    src_dir = Path(__file__).resolve().parents[2]  # <project>/src
    return src_dir / rel
