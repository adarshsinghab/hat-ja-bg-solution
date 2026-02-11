from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QIcon, QPixmap, QColor
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QFrame, QLabel,
    QPushButton, QFileDialog, QListWidget, QListWidgetItem, QProgressBar,
    QRadioButton, QLineEdit, QColorDialog, QMessageBox,
    QComboBox, QCheckBox, QSlider
)

from hatja.ui.resource_path import rpath
from hatja.engine.pipeline import process_batch

SUPPORTED_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}


class DropZone(QLabel):
    files_dropped = Signal(list)  # list[str]

    def __init__(self):
        super().__init__("Drag & Drop images / folder here\n(or use Select buttons)")
        self.setObjectName("DropZone")
        self.setAlignment(Qt.AlignCenter)
        self.setAcceptDrops(True)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event):
        urls = event.mimeData().urls()
        paths = [u.toLocalFile() for u in urls if u.isLocalFile()]
        if paths:
            self.files_dropped.emit(paths)
        event.acceptProposedAction()


class Worker(QThread):
    progress = Signal(int, int, str)  # done, total, filename
    done = Signal(str)
    fail = Signal(str)

    def __init__(
        self,
        paths: list[Path],
        out_dir: Path,
        transparent: bool,
        hex_color: str,
        quality_mode: str,
        enable_dehalo: bool,
        feather_px: int,
        alpha_smooth: int,
    ):
        super().__init__()
        self.paths = paths
        self.out_dir = out_dir
        self.transparent = transparent
        self.hex_color = hex_color
        self.quality_mode = quality_mode
        self.enable_dehalo = enable_dehalo
        self.feather_px = feather_px
        self.alpha_smooth = alpha_smooth

    def run(self):
        try:
            total = len(self.paths)
            done = 0

            def cb(name: str):
                nonlocal done
                done += 1
                self.progress.emit(done, total, name)

            # Backward compatible call:
            # If your pipeline doesn't yet accept the new knobs, it will still run.
            try:
                process_batch(
                    image_paths=self.paths,
                    out_dir=self.out_dir,
                    transparent=self.transparent,
                    hex_color=self.hex_color,
                    quality_mode=self.quality_mode,
                    enable_dehalo=self.enable_dehalo,
                    feather_px=self.feather_px,
                    alpha_smooth=self.alpha_smooth,
                    on_progress=cb
                )
            except TypeError:
                process_batch(
                    image_paths=self.paths,
                    out_dir=self.out_dir,
                    transparent=self.transparent,
                    hex_color=self.hex_color,
                    quality_mode=self.quality_mode,
                    on_progress=cb
                )

            self.done.emit(str(self.out_dir))
        except Exception as e:
            self.fail.emit(str(e))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Hat-Ja BG Solution")

        # Icon
        ico = rpath("hatja/assets/app.ico")
        if ico.exists():
            self.setWindowIcon(QIcon(str(ico)))

        self.paths: list[Path] = []
        self.worker: Worker | None = None

        root = QWidget()
        self.setCentralWidget(root)

        # Theme (dev + EXE)
        theme_qss = rpath("hatja/ui/theme.qss")
        if theme_qss.exists():
            self.setStyleSheet(theme_qss.read_text(encoding="utf-8"))

        main = QHBoxLayout(root)
        main.setContentsMargins(16, 16, 16, 16)
        main.setSpacing(16)

        # ---------------- LEFT CARD ----------------
        left = QFrame()
        left.setObjectName("Card")
        left_l = QVBoxLayout(left)
        left_l.setSpacing(10)

        title = QLabel("Hat-Ja BG Solution")
        title.setObjectName("Title")

        sub = QLabel("Offline • Batch BG Removal • Transparent / Solid HEX Background")
        sub.setObjectName("SubTitle")

        mascot = QLabel()
        mascot.setAlignment(Qt.AlignCenter)
        mascot.setMinimumHeight(260)

        mascot_path = rpath("hatja/assets/mascot.png")
        if mascot_path.exists():
            pm = QPixmap(str(mascot_path))
            mascot.setPixmap(pm.scaled(260, 260, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            mascot.setText("(Place mascot at: src/hatja/assets/mascot.png)")
            mascot.setObjectName("SubTitle")

        tip = QLabel("Tip: Drop a folder to auto-pick all images inside it.")
        tip.setObjectName("SubTitle")

        left_l.addWidget(title)
        left_l.addWidget(sub)
        left_l.addWidget(mascot)
        left_l.addWidget(tip)
        left_l.addStretch()

        # ---------------- RIGHT CARD ----------------
        right = QFrame()
        right.setObjectName("Card")
        right_l = QVBoxLayout(right)
        right_l.setSpacing(12)

        # Drop zone
        self.drop = DropZone()
        self.drop.files_dropped.connect(self.on_dropped)

        # Buttons row
        btn_row = QHBoxLayout()
        self.btn_images = QPushButton("Select Images")
        self.btn_folder = QPushButton("Select Folder")
        self.btn_images.clicked.connect(self.pick_images)
        self.btn_folder.clicked.connect(self.pick_folder)
        btn_row.addWidget(self.btn_images)
        btn_row.addWidget(self.btn_folder)

        # Selected list
        self.listw = QListWidget()
        self.listw.setMinimumHeight(220)

        # Background options
        opt_row = QHBoxLayout()
        self.rb_trans = QRadioButton("Transparent (PNG)")
        self.rb_solid = QRadioButton("Solid")
        self.rb_trans.setChecked(True)
        self.rb_trans.toggled.connect(self._sync_bg_controls)
        self.rb_solid.toggled.connect(self._sync_bg_controls)
        opt_row.addWidget(self.rb_trans)
        opt_row.addWidget(self.rb_solid)
        opt_row.addStretch()

        color_row = QHBoxLayout()
        self.hex_input = QLineEdit("#FFC0CB")
        self.hex_input.setMaxLength(7)
        self.btn_pick = QPushButton("Pick Color")
        self.btn_pick.setObjectName("Secondary")
        self.btn_pick.clicked.connect(self.pick_color)
        color_row.addWidget(QLabel("HEX:"))
        color_row.addWidget(self.hex_input)
        color_row.addWidget(self.btn_pick)

        # Quality
        quality_row = QHBoxLayout()
        quality_row.addWidget(QLabel("Quality:"))
        self.quality = QComboBox()
        self.quality.addItems(["Fast (U2Net)", "High (U2Net 512)", "Ultra (RMBG 1024)"])
        quality_row.addWidget(self.quality)
        quality_row.addStretch()

        # Pro toggles
        pro_row = QHBoxLayout()
        self.cb_dehalo = QCheckBox("De-halo / Edge Cleanup")
        self.cb_dehalo.setChecked(True)
        pro_row.addWidget(self.cb_dehalo)
        pro_row.addStretch()

        feather_row = QHBoxLayout()
        feather_row.addWidget(QLabel("Feather:"))
        self.sl_feather = QSlider(Qt.Horizontal)
        self.sl_feather.setMinimum(0)
        self.sl_feather.setMaximum(6)
        self.sl_feather.setValue(1)
        self.lbl_feather = QLabel("1 px")
        self.sl_feather.valueChanged.connect(lambda v: self.lbl_feather.setText(f"{v} px"))
        feather_row.addWidget(self.sl_feather, 1)
        feather_row.addWidget(self.lbl_feather)

        smooth_row = QHBoxLayout()
        smooth_row.addWidget(QLabel("Alpha Smooth:"))
        self.sl_smooth = QSlider(Qt.Horizontal)
        self.sl_smooth.setMinimum(0)
        self.sl_smooth.setMaximum(6)
        self.sl_smooth.setValue(2)
        self.lbl_smooth = QLabel("2")
        self.sl_smooth.valueChanged.connect(lambda v: self.lbl_smooth.setText(str(v)))
        smooth_row.addWidget(self.sl_smooth, 1)
        smooth_row.addWidget(self.lbl_smooth)

        # Run row
        run_row = QHBoxLayout()
        self.btn_start = QPushButton("Start Processing")
        self.btn_clear = QPushButton("Clear")
        self.btn_clear.setObjectName("Secondary")
        self.btn_start.clicked.connect(self.start)
        self.btn_clear.clicked.connect(self.clear_all)
        run_row.addWidget(self.btn_start)
        run_row.addWidget(self.btn_clear)

        self.progress = QProgressBar()
        self.status = QLabel("Ready.")
        self.status.setObjectName("SubTitle")

        # Layout order
        right_l.addWidget(self.drop)
        right_l.addLayout(btn_row)
        right_l.addWidget(self.listw)
        right_l.addLayout(opt_row)
        right_l.addLayout(color_row)
        right_l.addLayout(quality_row)
        right_l.addLayout(pro_row)
        right_l.addLayout(feather_row)
        right_l.addLayout(smooth_row)
        right_l.addLayout(run_row)
        right_l.addWidget(self.progress)
        right_l.addWidget(self.status)

        main.addWidget(left, 1)
        main.addWidget(right, 2)

        self._sync_bg_controls()

    # ---------------- helpers ----------------

    def _sync_bg_controls(self):
        solid = self.rb_solid.isChecked()
        self.hex_input.setEnabled(solid)
        self.btn_pick.setEnabled(solid)

    # ---------------- Drag & Drop handlers ----------------

    def on_dropped(self, paths: list[str]):
        picked: list[Path] = []
        for p in paths:
            pp = Path(p)
            if pp.is_dir():
                picked.extend(self.collect_from_folder(pp))
            elif pp.is_file() and pp.suffix.lower() in SUPPORTED_EXTS:
                picked.append(pp)

        # Deduplicate preserve order
        seen = set()
        final = []
        for x in picked:
            s = str(x).lower()
            if s not in seen:
                seen.add(s)
                final.append(x)

        self.paths = final
        self.refresh()

    # ---------------- Normal pickers ----------------

    def pick_images(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "Select Images", str(Path.home()),
            "Images (*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff)"
        )
        if not files:
            return
        self.paths = [Path(f) for f in files]
        self.refresh()

    def pick_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Folder", str(Path.home()))
        if not folder:
            return
        self.paths = self.collect_from_folder(Path(folder))
        self.refresh()

    def collect_from_folder(self, folder: Path) -> list[Path]:
        out = []
        for p in folder.rglob("*"):
            if p.is_file() and p.suffix.lower() in SUPPORTED_EXTS:
                out.append(p)
        return out

    def refresh(self):
        self.listw.clear()
        for p in self.paths:
            self.listw.addItem(QListWidgetItem(str(p)))
        self.status.setText(f"Loaded {len(self.paths)} file(s).")

    def clear_all(self):
        self.paths = []
        self.listw.clear()
        self.progress.setValue(0)
        self.status.setText("Ready.")

    def pick_color(self):
        c = QColorDialog.getColor(QColor(self.hex_input.text().strip() or "#FFC0CB"), self, "Pick Color")
        if c.isValid():
            self.hex_input.setText(c.name().upper())

    def start(self):
        if not self.paths:
            QMessageBox.warning(self, "No files", "Select images/folder or drag & drop first.")
            return

        out_dir = Path.cwd() / "output"
        out_dir.mkdir(parents=True, exist_ok=True)

        transparent = self.rb_trans.isChecked()
        hex_color = self.hex_input.text().strip().upper()

        if not transparent:
            if not (hex_color.startswith("#") and len(hex_color) == 7):
                QMessageBox.warning(self, "Invalid HEX", "HEX must be like #RRGGBB")
                return

        quality_mode = self.quality.currentText()
        enable_dehalo = self.cb_dehalo.isChecked()
        feather_px = int(self.sl_feather.value())
        alpha_smooth = int(self.sl_smooth.value())

        self.btn_start.setDisabled(True)
        self.progress.setValue(0)
        self.status.setText("Processing...")

        self.worker = Worker(
            self.paths,
            out_dir,
            transparent,
            hex_color,
            quality_mode,
            enable_dehalo,
            feather_px,
            alpha_smooth
        )
        self.worker.progress.connect(self.on_progress)
        self.worker.done.connect(self.on_done)
        self.worker.fail.connect(self.on_fail)
        self.worker.start()

    def on_progress(self, done: int, total: int, name: str):
        self.progress.setValue(int(done * 100 / max(total, 1)))
        self.status.setText(f"{done}/{total} • {name}")

    def on_done(self, out_dir: str):
        self.btn_start.setDisabled(False)
        self.status.setText(f"Done. Output: {out_dir}")
        QMessageBox.information(self, "Done", f"Output folder:\n{out_dir}")

    def on_fail(self, err: str):
        self.btn_start.setDisabled(False)
        self.status.setText("Failed.")
        QMessageBox.critical(self, "Error", err)
