from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout

from app.settings import APP_NAME, APP_SUBTITLE


class Header(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("header")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 7, 14, 7)
        texts = QVBoxLayout()
        texts.setSpacing(0)
        title = QLabel(APP_NAME)
        title.setObjectName("title")
        subtitle = QLabel(APP_SUBTITLE)
        subtitle.setObjectName("subtitle")
        subtitle.setWordWrap(True)
        texts.addWidget(title)
        texts.addWidget(subtitle)
        layout.addLayout(texts, 1)
        self.status = QLabel("Siap")
        self.status.setObjectName("status")
        layout.addWidget(self.status)

    def set_status(self, text):
        self.status.setText(text)
