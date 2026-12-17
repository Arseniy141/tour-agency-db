from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QComboBox, QPushButton, QMessageBox
)
from PyQt6.QtCore import Qt


ROLES = [
    "Администратор",
    "Менеджер по работе с клиентами",
    "Менеджер по направлениям и туроператорам",
    "Администрация",
]


class LoginWindow(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Вход в систему — Туристическое агентство")
        self.setFixedSize(380, 180)
        self.selected_role = None

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        title = QLabel("Выберите категорию пользователя:")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 14px; font-weight: bold;")
        layout.addWidget(title)

        self.role_combo = QComboBox()
        self.role_combo.addItems(ROLES)
        layout.addWidget(self.role_combo)

        btn_login = QPushButton("Войти")
        btn_login.setFixedHeight(35)
        btn_login.clicked.connect(self.handle_login)
        layout.addWidget(btn_login)

    def handle_login(self):
        self.selected_role = self.role_combo.currentText()
        self.accept()