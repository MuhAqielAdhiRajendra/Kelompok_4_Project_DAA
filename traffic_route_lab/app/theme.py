"""Tema gelap ala aplikasi navigasi malam (Fusion + stylesheet), menyatu dengan peta."""
from PySide6.QtGui import QColor, QFont, QPalette

ACCENT = "#1688ff"
BG = "#0f1113"
SURFACE = "#16191c"
RAISED = "#1d2125"
BORDER = "#262b30"
TEXT = "#d7dce1"
MUTED = "#7d868f"

STYLESHEET = f"""
QMainWindow, QWidget#central {{ background: {BG}; }}
QWidget {{ color: {TEXT}; font-size: 9pt; }}
QToolTip {{ background: {RAISED}; color: {TEXT}; border: 1px solid {BORDER}; padding: 4px; }}
QFrame#header {{ background: {BG}; border-bottom: 1px solid {BORDER}; }}
QLabel#title {{ font-size: 12.5pt; font-weight: 700; color: #f1f3f4; }}
QLabel#subtitle {{ font-size: 8.5pt; color: {MUTED}; }}
QLabel#status {{ background: {RAISED}; border: 1px solid {BORDER}; border-radius: 11px; padding: 3px 12px;
                 color: #8ab4f8; font-weight: 600; }}
QLabel[muted="true"] {{ color: {MUTED}; font-size: 8.5pt; }}
QGroupBox {{
    background: transparent; border: none; border-top: 1px solid {BORDER};
    margin-top: 16px; padding: 12px 2px 4px 2px; font-weight: 600;
}}
QGroupBox::title {{ subcontrol-origin: margin; left: 0px; padding: 0 4px 0 0; color: {MUTED};
                    font-size: 8pt; text-transform: uppercase; letter-spacing: 1px; }}
QPushButton {{
    background: {RAISED}; border: 1px solid {BORDER}; border-radius: 6px; padding: 6px 10px; color: {TEXT};
}}
QPushButton:hover {{ background: #252a2f; border-color: #353b42; }}
QPushButton:pressed {{ background: #2b3137; }}
QPushButton:disabled {{ color: #4d545b; background: {SURFACE}; }}
QPushButton[primary="true"] {{ background: {ACCENT}; color: white; border: none; font-weight: 600; }}
QPushButton[primary="true"]:hover {{ background: #3a9bff; }}
QPushButton[primary="true"]:disabled {{ background: #1c3a5e; color: #7d93ad; }}
QComboBox {{ background: {RAISED}; border: 1px solid {BORDER}; border-radius: 6px; padding: 4px 6px; }}
QComboBox QAbstractItemView {{ background: {RAISED}; border: 1px solid {BORDER}; selection-background-color: {ACCENT}; }}
QCheckBox, QRadioButton {{ spacing: 7px; }}
QCheckBox::indicator, QRadioButton::indicator {{ width: 13px; height: 13px; border: 1.5px solid #4a525a; background: {RAISED}; }}
QCheckBox::indicator {{ border-radius: 3px; }}
QRadioButton::indicator {{ border-radius: 7px; }}
QCheckBox::indicator:checked, QRadioButton::indicator:checked {{ background: {ACCENT}; border-color: {ACCENT}; }}
QCheckBox::indicator:hover, QRadioButton::indicator:hover {{ border-color: #8ab4f8; }}
QTabWidget::pane {{ border: none; background: {SURFACE}; }}
QTabBar {{ background: {BG}; }}
QTabBar::tab {{ background: transparent; padding: 8px 12px; margin-right: 2px; color: {MUTED}; border: none; }}
QTabBar::tab:selected {{ color: #8ab4f8; border-bottom: 2px solid {ACCENT}; font-weight: 600; }}
QTableWidget {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 6px; gridline-color: {BORDER};
                alternate-background-color: {RAISED}; }}
QHeaderView::section {{ background: {RAISED}; color: {MUTED}; border: none; border-bottom: 1px solid {BORDER};
                        padding: 4px; font-weight: 600; }}
QTableCornerButton::section {{ background: {RAISED}; border: none; }}
QListWidget, QTextEdit {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 6px; }}
QProgressBar {{ border: none; border-radius: 4px; background: {RAISED}; text-align: center; height: 13px;
                color: {TEXT}; font-size: 8pt; }}
QProgressBar::chunk {{ background: {ACCENT}; border-radius: 4px; }}
QSlider::groove:horizontal {{ height: 4px; background: {RAISED}; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: {ACCENT}; border-radius: 2px; }}
QSlider::handle:horizontal {{ background: #e8eaed; width: 12px; margin: -5px 0; border-radius: 6px; }}
QScrollArea {{ border: none; background: {BG}; }}
QScrollArea > QWidget > QWidget {{ background: {BG}; }}
QScrollBar:vertical {{ background: transparent; width: 8px; }}
QScrollBar::handle:vertical {{ background: #2c3137; border-radius: 4px; min-height: 24px; }}
QScrollBar:horizontal {{ background: transparent; height: 8px; }}
QScrollBar::handle:horizontal {{ background: #2c3137; border-radius: 4px; min-width: 24px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QSplitter::handle {{ background: {BORDER}; width: 1px; }}
QStatusBar {{ background: {BG}; color: {MUTED}; border-top: 1px solid {BORDER}; }}
QMenu {{ background: {RAISED}; border: 1px solid {BORDER}; padding: 4px; }}
QMenu::item {{ padding: 5px 18px; }}
QMenu::item:selected {{ background: {ACCENT}; color: white; }}
QMenu::item:disabled {{ color: #e8eaed; font-weight: 600; }}
"""


def apply_theme(app):
    app.setStyle("Fusion")
    palette = QPalette()
    for role, value in [(QPalette.Window, BG), (QPalette.Base, SURFACE), (QPalette.AlternateBase, RAISED),
                        (QPalette.Text, TEXT), (QPalette.WindowText, TEXT), (QPalette.Button, RAISED),
                        (QPalette.ButtonText, TEXT), (QPalette.Highlight, ACCENT),
                        (QPalette.HighlightedText, "#ffffff"), (QPalette.ToolTipBase, RAISED),
                        (QPalette.ToolTipText, TEXT), (QPalette.PlaceholderText, MUTED)]:
        palette.setColor(role, QColor(value))
    app.setPalette(palette)
    app.setFont(QFont("Segoe UI", 9))
    app.setStyleSheet(STYLESHEET)
