#!/usr/bin/env python3
"""
Wand & Impulse Proton Control — Sleek desktop control panel for Impulse & Wand 12 on Linux/Proton.
Provides a live UI Scale Slider (65%–150%), borderless dark-mode toggle, client switcher,
and one-click Steam Launch Options helper.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

HOME = Path.home()
CFG_DIR = HOME / ".config/wand-proton"
CFG_FILE = CFG_DIR / "config.json"
WP_DIR = HOME / ".local/share/wand-proton"
PATCHED_CACHY = HOME / ".local/share/Steam/compatibilitytools.d/Proton-CachyOS-Wand"
STEAM_DIR = HOME / ".local/share/Steam"

DEFAULT_CONFIG = {
    "client": "impulse",
    "scale_percent": 90,
    "borderless_dark": True,
    "close_on_game_exit": True,
    "default_appid": "1091500",
}


def load_config() -> dict:
    cfg = dict(DEFAULT_CONFIG)
    if CFG_FILE.is_file():
        try:
            cfg.update(json.loads(CFG_FILE.read_text(encoding="utf-8")))
        except Exception:
            pass
    return cfg


def save_config(cfg: dict) -> None:
    CFG_DIR.mkdir(parents=True, exist_ok=True)
    CFG_FILE.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")


class ControlWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.cfg = load_config()
        self.setWindowTitle("Impulse / Wand Proton Control")
        self.setMinimumSize(540, 520)
        self.resize(540, 520)
        self._apply_theme()
        self._build_ui()
        self._sync_ui()

    def _apply_theme(self) -> None:
        self.setStyleSheet("""
            QMainWindow {
                background-color: #0d100c;
            }
            QWidget {
                background-color: #0d100c;
                color: #e6ece2;
                font-family: "Inter", "Noto Sans", sans-serif;
                font-size: 13px;
            }
            QLabel {
                background-color: transparent;
            }
            QFrame#card {
                background-color: #151a13;
                border: 1px solid #263022;
                border-radius: 10px;
            }
            QLabel#title {
                font-size: 18px;
                font-weight: 700;
                color: #c6ff3d;
                letter-spacing: 0.5px;
            }
            QLabel#subtitle {
                color: #8f9c88;
                font-size: 12px;
            }
            QLabel#section {
                font-size: 11px;
                font-weight: 700;
                color: #8f9c88;
                letter-spacing: 1px;
            }
            QLabel#scaleValue {
                font-size: 18px;
                font-weight: 700;
                color: #c6ff3d;
            }
            QPushButton {
                background-color: #1d241a;
                color: #dce4d7;
                border: 1px solid #2f3b2a;
                border-radius: 6px;
                padding: 7px 12px;
                font-weight: 600;
            }
            QPushButton#preset {
                padding: 6px 4px;
                min-width: 54px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #273123;
                border-color: #4c6142;
            }
            QPushButton:checked {
                background-color: #c6ff3d;
                color: #0d100c;
                border-color: #c6ff3d;
            }
            QPushButton#primary {
                background-color: #c6ff3d;
                color: #0d100c;
                border: none;
                padding: 10px 16px;
                font-size: 13px;
                font-weight: 700;
            }
            QPushButton#primary:hover {
                background-color: #d6ff70;
            }
            QSlider {
                background-color: transparent;
            }
            QSlider::groove:horizontal {
                height: 6px;
                background: #232c1f;
                border-radius: 3px;
            }
            QSlider::sub-page:horizontal {
                background: #c6ff3d;
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background: #c6ff3d;
                border: 2px solid #0d100c;
                width: 16px;
                height: 16px;
                margin: -6px 0;
                border-radius: 9px;
            }
            QCheckBox {
                background-color: transparent;
                spacing: 8px;
                color: #dce4d7;
            }
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
                border-radius: 4px;
                border: 1px solid #3c4b35;
                background: #10140f;
            }
            QCheckBox::indicator:checked {
                background: #c6ff3d;
                border-color: #c6ff3d;
            }
        """)

    def _build_ui(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)
        lay = QVBoxLayout(root)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(12)

        # Header
        hdr = QVBoxLayout()
        hdr.setSpacing(2)
        title = QLabel("IMPULSE / WAND PROTON CONTROL")
        title.setObjectName("title")
        sub = QLabel("Native Proton-CachyOS (ntsync) launcher • Real Steam prefixes")
        sub.setObjectName("subtitle")
        hdr.addWidget(title)
        hdr.addWidget(sub)
        lay.addLayout(hdr)

        # Client Card
        c_card = QFrame()
        c_card.setObjectName("card")
        c_lay = QVBoxLayout(c_card)
        c_lay.setContentsMargins(14, 12, 14, 12)
        c_lay.setSpacing(8)
        lbl = QLabel("TRAINER CLIENT")
        lbl.setObjectName("section")
        c_lay.addWidget(lbl)

        btn_row = QHBoxLayout()
        self.client_group = QButtonGroup(self)
        self.btn_impulse = QPushButton("Impulse (Native Rust)")
        self.btn_impulse.setCheckable(True)
        self.btn_wand = QPushButton("Wand 12 (Official)")
        self.btn_wand.setCheckable(True)
        self.client_group.addButton(self.btn_impulse)
        self.client_group.addButton(self.btn_wand)
        self.btn_impulse.clicked.connect(lambda: self._set_client("impulse"))
        self.btn_wand.clicked.connect(lambda: self._set_client("wand"))
        btn_row.addWidget(self.btn_impulse)
        btn_row.addWidget(self.btn_wand)
        c_lay.addLayout(btn_row)
        lay.addWidget(c_card)

        # Scale Slider Card
        s_card = QFrame()
        s_card.setObjectName("card")
        s_lay = QVBoxLayout(s_card)
        s_lay.setContentsMargins(14, 12, 14, 12)
        s_lay.setSpacing(8)

        s_top = QHBoxLayout()
        s_lbl = QLabel("UI SCALE (WINE DPI)")
        s_lbl.setObjectName("section")
        self.scale_val_lbl = QLabel("90% (86 DPI)")
        self.scale_val_lbl.setObjectName("scaleValue")
        s_top.addWidget(s_lbl)
        s_top.addStretch()
        s_top.addWidget(self.scale_val_lbl)
        s_lay.addLayout(s_top)

        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setMinimum(65)
        self.slider.setMaximum(150)
        self.slider.setSingleStep(5)
        self.slider.setPageStep(5)
        self.slider.valueChanged.connect(self._on_slider_change)
        s_lay.addWidget(self.slider)

        presets = QHBoxLayout()
        presets.setSpacing(6)
        for pct in (75, 85, 95, 100, 115, 125):
            b = QPushButton(f"{pct}%")
            b.setObjectName("preset")
            b.clicked.connect(lambda _=False, p=pct: self.slider.setValue(p))
            presets.addWidget(b)
        s_lay.addLayout(presets)
        lay.addWidget(s_card)

        # Options Card
        o_card = QFrame()
        o_card.setObjectName("card")
        o_lay = QVBoxLayout(o_card)
        o_lay.setContentsMargins(14, 12, 14, 12)
        o_lay.setSpacing(8)
        o_lbl = QLabel("WINDOW & SESSION OPTIONS")
        o_lbl.setObjectName("section")
        o_lay.addWidget(o_lbl)

        self.chk_borderless = QCheckBox("Zero white outlines (dark borderless Win32 frame)")
        self.chk_borderless.toggled.connect(self._on_opt_change)
        self.chk_autoclose = QCheckBox("Auto-close Impulse / Wand when Steam game exits")
        self.chk_autoclose.toggled.connect(self._on_opt_change)
        o_lay.addWidget(self.chk_borderless)
        o_lay.addWidget(self.chk_autoclose)
        lay.addWidget(o_card)

        # Steam Launch Options Card
        st_card = QFrame()
        st_card.setObjectName("card")
        st_lay = QVBoxLayout(st_card)
        st_lay.setContentsMargins(14, 12, 14, 12)
        st_lay.setSpacing(6)
        st_lbl = QLabel("STEAM LAUNCH OPTIONS (PASTE INTO ANY STEAM GAME)")
        st_lbl.setObjectName("section")
        st_lay.addWidget(st_lbl)

        cmd_row = QHBoxLayout()
        self.cmd_lbl = QLabel("impulse-proton %command%")
        self.cmd_lbl.setStyleSheet(
            "background:#0a0d09; border:1px solid #263022; border-radius:6px; "
            "padding:7px 10px; font-family:monospace; color:#c6ff3d;"
        )
        self.cmd_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.btn_copy = QPushButton("Copy")
        self.btn_copy.clicked.connect(self._copy_cmd)
        cmd_row.addWidget(self.cmd_lbl, 1)
        cmd_row.addWidget(self.btn_copy)
        st_lay.addLayout(cmd_row)
        lay.addWidget(st_card)

        # Action Row
        act_row = QHBoxLayout()
        self.btn_relaunch = QPushButton("Apply Scale && Relaunch Now")
        self.btn_relaunch.setObjectName("primary")
        self.btn_relaunch.clicked.connect(self._apply_and_relaunch)
        self.btn_stop = QPushButton("Stop Trainer")
        self.btn_stop.clicked.connect(self._stop_trainer)
        act_row.addWidget(self.btn_relaunch, 2)
        act_row.addWidget(self.btn_stop, 1)
        lay.addLayout(act_row)

        self.status_lbl = QLabel("Ready — changes save automatically.")
        self.status_lbl.setObjectName("subtitle")
        lay.addWidget(self.status_lbl)

    def _sync_ui(self) -> None:
        is_impulse = self.cfg.get("client", "impulse") == "impulse"
        self.btn_impulse.setChecked(is_impulse)
        self.btn_wand.setChecked(not is_impulse)
        self.slider.setValue(int(self.cfg.get("scale_percent", 90)))
        self.chk_borderless.setChecked(bool(self.cfg.get("borderless_dark", True)))
        self.chk_autoclose.setChecked(bool(self.cfg.get("close_on_game_exit", True)))
        self._update_labels()

    def _update_labels(self) -> None:
        pct = self.slider.value()
        dpi = round(96 * pct / 100)
        self.scale_val_lbl.setText(f"{pct}% ({dpi} DPI)")
        cmd = "impulse-proton %command%" if self.cfg["client"] == "impulse" else "wand-proton %command%"
        self.cmd_lbl.setText(cmd)

    def _set_client(self, client: str) -> None:
        self.cfg["client"] = client
        save_config(self.cfg)
        self._update_labels()
        self.status_lbl.setText(f"Client set to {client.capitalize()}.")

    def _on_slider_change(self, val: int) -> None:
        self.cfg["scale_percent"] = val
        save_config(self.cfg)
        self._update_labels()

    def _on_opt_change(self) -> None:
        self.cfg["borderless_dark"] = self.chk_borderless.isChecked()
        self.cfg["close_on_game_exit"] = self.chk_autoclose.isChecked()
        save_config(self.cfg)

    def _copy_cmd(self) -> None:
        QApplication.clipboard().setText(self.cmd_lbl.text())
        self.btn_copy.setText("Copied!")
        QTimer.singleShot(1400, lambda: self.btn_copy.setText("Copy"))

    def _stop_trainer(self) -> None:
        appid = self.cfg.get("default_appid", "1091500")
        pfx = STEAM_DIR / "steamapps/compatdata" / appid / "pfx"
        ws = PATCHED_CACHY / "files/bin/wineserver"
        subprocess.run(["pkill", "-f", "Impulse.exe"], stderr=subprocess.DEVNULL)
        subprocess.run(["pkill", "-f", "Wand.exe"], stderr=subprocess.DEVNULL)
        if ws.is_file() and pfx.is_dir():
            env = dict(os.environ, WINEPREFIX=str(pfx))
            subprocess.run([str(ws), "-k"], env=env, stderr=subprocess.DEVNULL)
        self.status_lbl.setText("Stopped running trainer.")

    def _apply_and_relaunch(self) -> None:
        save_config(self.cfg)
        self._stop_trainer()
        exe = HOME / ".local/bin" / ("impulse-proton" if self.cfg["client"] == "impulse" else "wand-proton")
        subprocess.Popen([str(exe), "--standalone"], start_new_session=True)
        pct = self.cfg["scale_percent"]
        self.status_lbl.setText(f"Relaunched {self.cfg['client'].capitalize()} at {pct}% scale on real Cyberpunk prefix!")


def main() -> int:
    app = QApplication(sys.argv)
    win = ControlWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
