from PyQt6.QtWidgets import (
    QDialog, QFormLayout, QLineEdit, QComboBox, QCheckBox,
    QPushButton, QHBoxLayout, QMessageBox
)
from database.queries import (
    get_app_users_logins, create_app_user, change_app_user_password, delete_app_user
)

ROLES = [
    "Администратор",
    "Менеджер по работе с клиентами",
    "Менеджер по работе с направлениями и туроператорами",
    "Администрация",
]


class NewAccountDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Добавление пользователя")
        self.setFixedWidth(420)

        layout = QFormLayout(self)

        self.login_edit = QLineEdit()
        layout.addRow("Логин*:", self.login_edit)

        self.role_combo = QComboBox()
        self.role_combo.addItems(ROLES)
        layout.addRow("Роль*:", self.role_combo)

        self.pass_edit = QLineEdit()
        self.pass_edit.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addRow("Пароль*:", self.pass_edit)

        self.confirm_edit = QLineEdit()
        self.confirm_edit.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addRow("Подтверждение*:", self.confirm_edit)

        self.show_cb = QCheckBox("Показать пароль")
        self.show_cb.toggled.connect(self._toggle)
        layout.addRow("", self.show_cb)

        btns = QHBoxLayout()
        btn_create = QPushButton("Создать")
        btn_create.clicked.connect(self.on_create)
        btn_cancel = QPushButton("Отмена")
        btn_cancel.clicked.connect(self.reject)
        btns.addWidget(btn_create)
        btns.addWidget(btn_cancel)
        layout.addRow(btns)

    def _toggle(self, checked: bool):
        mode = QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password
        self.pass_edit.setEchoMode(mode)
        self.confirm_edit.setEchoMode(mode)

    def on_create(self):
        login = self.login_edit.text().strip()
        pwd = self.pass_edit.text()
        confirm = self.confirm_edit.text()
        role = self.role_combo.currentText()

        if not login or not pwd:
            QMessageBox.warning(self, "Ошибка", "Заполните логин и пароль.")
            return
        if pwd != confirm:
            QMessageBox.warning(self, "Ошибка", "Пароли не совпадают.")
            return

        try:
            create_app_user(login, pwd, role)
            QMessageBox.information(self, "Успех", f"Пользователь «{login}» создан.")
            self.accept()
        except (ValueError, RuntimeError) as e:
            QMessageBox.warning(self, "Ошибка", str(e))


class ChangePasswordDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Изменение пароля")
        self.setFixedWidth(360)

        layout = QFormLayout(self)

        self.login_combo = QComboBox()
        self.login_combo.addItems(get_app_users_logins())
        layout.addRow("Логин:", self.login_combo)

        self.pass_edit = QLineEdit()
        self.pass_edit.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addRow("Новый пароль*:", self.pass_edit)

        self.confirm_edit = QLineEdit()
        self.confirm_edit.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addRow("Подтверждение*:", self.confirm_edit)

        self.show_cb = QCheckBox("Показать пароль")
        self.show_cb.toggled.connect(self._toggle)
        layout.addRow("", self.show_cb)

        btns = QHBoxLayout()
        btn_save = QPushButton("Изменить")
        btn_save.clicked.connect(self.on_change)
        btn_cancel = QPushButton("Отмена")
        btn_cancel.clicked.connect(self.reject)
        btns.addWidget(btn_save)
        btns.addWidget(btn_cancel)
        layout.addRow(btns)

    def _toggle(self, checked: bool):
        mode = QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password
        self.pass_edit.setEchoMode(mode)
        self.confirm_edit.setEchoMode(mode)

    def on_change(self):
        login = self.login_combo.currentText()
        pwd = self.pass_edit.text()
        confirm = self.confirm_edit.text()

        if not pwd:
            QMessageBox.warning(self, "Ошибка", "Введите новый пароль.")
            return
        if pwd != confirm:
            QMessageBox.warning(self, "Ошибка", "Пароли не совпадают.")
            return

        try:
            change_app_user_password(login, pwd)
            QMessageBox.information(self, "Успех", f"Пароль для «{login}» изменён.")
            self.accept()
        except (ValueError, RuntimeError) as e:
            QMessageBox.warning(self, "Ошибка", str(e))


class DeleteAccountDialog(QDialog):
    def __init__(self, current_login: str, parent=None):
        super().__init__(parent)
        self.current_login = current_login
        self.setWindowTitle("Удаление пользователя")
        self.setFixedWidth(340)

        layout = QFormLayout(self)

        self.login_combo = QComboBox()
        self.login_combo.addItems(get_app_users_logins())
        layout.addRow("Логин:", self.login_combo)

        btns = QHBoxLayout()
        btn_delete = QPushButton("Удалить")
        btn_delete.clicked.connect(self.on_delete)
        btn_cancel = QPushButton("Отмена")
        btn_cancel.clicked.connect(self.reject)
        btns.addWidget(btn_delete)
        btns.addWidget(btn_cancel)
        layout.addRow(btns)

    def on_delete(self):
        login = self.login_combo.currentText()
        if login == self.current_login:
            QMessageBox.warning(self, "Запрещено", "Нельзя удалить текущую учётную запись.")
            return

        reply = QMessageBox.question(
            self,
            "Подтверждение",
            f"Удалить учётную запись «{login}»?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                delete_app_user(login)
                QMessageBox.information(self, "Успех", f"Пользователь «{login}» удалён.")
                self.accept()
            except (ValueError, RuntimeError) as e:
                QMessageBox.warning(self, "Ошибка", str(e))