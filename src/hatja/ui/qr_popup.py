from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel, QPushButton, QFrame

from hatja.ui.resource_path import rpath

class QRPopup(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Hat-Ja BG Solution")
        self.setModal(False)
        self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        self.setMinimumWidth(480)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 14, 14, 14)

        card = QFrame()
        card.setObjectName("Card")
        outer.addWidget(card)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        title = QLabel("Scan QR")
        title.setObjectName("QRTitle")
        title.setAlignment(Qt.AlignCenter)

        img = QLabel()
        img.setAlignment(Qt.AlignCenter)

        qr_path = rpath("hatja/assets/qr.png")
        if qr_path.exists():
            pm = QPixmap(str(qr_path))
            img.setPixmap(pm.scaled(280, 280, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            img.setText("(qr.png missing in assets)")

        line1 = QLabel("Maja aa rha na chalo mujhe ab Ciggrate pilao")
        line1.setObjectName("QRLine1")
        line1.setWordWrap(True)
        line1.setAlignment(Qt.AlignCenter)

        line2 = QLabel("with bahut saara ♥ adarsh")
        line2.setObjectName("QRLine2")
        line2.setAlignment(Qt.AlignCenter)

        btn = QPushButton("Close")
        btn.setObjectName("Secondary")
        btn.clicked.connect(self.close)

        layout.addWidget(title)
        layout.addWidget(img)
        layout.addWidget(line1)
        layout.addWidget(line2)
        layout.addWidget(btn, alignment=Qt.AlignCenter)
