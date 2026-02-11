import os
import sys

# CPU-only
os.environ.setdefault("QT_OPENGL", "software")
os.environ.setdefault("QT_QUICK_BACKEND", "software")
os.environ.setdefault("QSG_RHI_BACKEND", "software")
os.environ.setdefault("ORT_DISABLE_GPU", "1")

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from hatja.ui.resource_path import rpath
from hatja.ui.main_window import MainWindow
from hatja.ui.qr_popup import QRPopup


def main():
    app = QApplication(sys.argv)

    theme_qss = rpath("hatja/ui/theme.qss")
    if theme_qss.exists():
        app.setStyleSheet(theme_qss.read_text(encoding="utf-8"))

    app.setApplicationName("Hat-Ja BG Solution")

    ico = rpath("hatja/assets/app.ico")
    if ico.exists():
        app.setWindowIcon(QIcon(str(ico)))

    w = MainWindow()
    w.show()

    # Popup QR (cancelable)
    qr = QRPopup(w)
    qr.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
