from PyQt6.QtWidgets import (
    QDialog, QFormLayout, QLineEdit, QCheckBox, QPushButton, QHBoxLayout, QMessageBox
)
from database.queries import authenticate_user, ensure_default_admin


class LoginDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Авторизация")
        self.setFixedWidth(340)

        self.user_login = None
        self.user_role = None

        layout = QFormLayout(self)

        self.login_edit = QLineEdit()
        self.login_edit.setPlaceholderText("Введите логин")
        layout.addRow("Логин:", self.login_edit)

        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_edit.setPlaceholderText("Введите пароль")
        layout.addRow("Пароль:", self.password_edit)

        self.show_pass_cb = QCheckBox("Показать пароль")
        self.show_pass_cb.toggled.connect(self._toggle_password)
        layout.addRow("", self.show_pass_cb)

        btns = QHBoxLayout()
        btn_login = QPushButton("Войти")
        btn_login.setDefault(True)
        btn_login.clicked.connect(self.on_login)

        btn_cancel = QPushButton("Отмена")
        btn_cancel.clicked.connect(self.reject)

        btns.addWidget(btn_login)
        btns.addWidget(btn_cancel)
        layout.addRow(btns)

        try:
            ensure_default_admin()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка БД", f"Не удалось подключиться к БД:\n{e}")

    def _toggle_password(self, checked: bool):
        mode = QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password
        self.password_edit.setEchoMode(mode)

    def on_login(self):
        login = self.login_edit.text().strip()
        password = self.password_edit.text()

        if not login or not password:
            QMessageBox.warning(self, "Ошибка", "Введите логин и пароль.")
            return

        try:
            result = authenticate_user(login, password)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка БД", str(e))
            return

        if not result:
            QMessageBox.warning(self, "Ошибка входа", "Неверный логин или пароль.")
            self.password_edit.clear()
            self.password_edit.setFocus()
            return

        self.user_login, self.user_role = result
        self.accept()