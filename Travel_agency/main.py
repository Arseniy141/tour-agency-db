import sys
from PyQt6.QtWidgets import QApplication
from ui.forms.login_dialog import LoginDialog
from ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)

    login_dialog = LoginDialog()
    if login_dialog.exec() != LoginDialog.DialogCode.Accepted:
        sys.exit(0)

    window = MainWindow(role=login_dialog.user_role, login=login_dialog.user_login)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()