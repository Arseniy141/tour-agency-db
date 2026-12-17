from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QHBoxLayout,
    QLineEdit, QPushButton, QMessageBox
)
from database.queries import add_person, update_person, delete_person


class PersonForm(QDialog):
    def __init__(self, parent=None, row_data: dict = None):
        super().__init__(parent)
        self.is_edit = row_data is not None
        self.id_person = int(row_data["id_person"]) if self.is_edit else None

        self.setWindowTitle(
            f"Редактирование физ. лица (ID: {self.id_person})"
            if self.is_edit
            else "Добавление физического лица"
        )
        self.setFixedSize(460, 380)

        layout = QVBoxLayout(self)
        form_layout = QFormLayout()

        if self.is_edit:
            self.id_input = QLineEdit(str(self.id_person))
            self.id_input.setReadOnly(True)
            self.id_input.setStyleSheet("background-color: #f0f0f0;")
            form_layout.addRow("Код физ. лица:", self.id_input)

        self.full_name_input = QLineEdit(row_data.get("full_name", "") if self.is_edit else "")
        self.full_name_input.setMaxLength(100)
        self.full_name_input.setPlaceholderText("Иванов Иван Иванович")
        form_layout.addRow("ФИО*:", self.full_name_input)

        self.inn_input = QLineEdit(row_data.get("inn", "") if self.is_edit else "")
        self.inn_input.setMaxLength(12)
        self.inn_input.setPlaceholderText("12 цифр")
        form_layout.addRow("ИНН:", self.inn_input)

        self.snils_input = QLineEdit(row_data.get("snils", "") if self.is_edit else "")
        self.snils_input.setMaxLength(14)
        self.snils_input.setPlaceholderText("111-222-333 44")
        form_layout.addRow("СНИЛС:", self.snils_input)

        self.address_input = QLineEdit(row_data.get("address", "") if self.is_edit else "")
        self.address_input.setMaxLength(100)
        form_layout.addRow("Адрес:", self.address_input)

        self.phone_input = QLineEdit(row_data.get("phone", "") if self.is_edit else "")
        self.phone_input.setMaxLength(20)
        self.phone_input.setPlaceholderText("+7(999)123-45-67")
        form_layout.addRow("Телефон:", self.phone_input)

        self.email_input = QLineEdit(row_data.get("email", "") if self.is_edit else "")
        self.email_input.setMaxLength(50)
        form_layout.addRow("Email:", self.email_input)

        self.passport_input = QLineEdit(row_data.get("passport", "") if self.is_edit else "")
        self.passport_input.setMaxLength(20)
        self.passport_input.setPlaceholderText("40 12 555666")
        form_layout.addRow("Паспорт:", self.passport_input)

        self.foreign_passport_input = QLineEdit(
            row_data.get("foreign_passport", "") if self.is_edit else ""
        )
        self.foreign_passport_input.setMaxLength(20)
        self.foreign_passport_input.setPlaceholderText("75 1234567")
        form_layout.addRow("Загранпаспорт:", self.foreign_passport_input)

        layout.addLayout(form_layout)

        # Кнопки управления
        btn_layout = QHBoxLayout()

        btn_save = QPushButton("Сохранить")
        btn_save.clicked.connect(self.on_save)
        btn_layout.addWidget(btn_save)

        if self.is_edit:
            btn_delete = QPushButton("Удалить")
            btn_delete.setStyleSheet("color: #b00020;")
            btn_delete.clicked.connect(self.on_delete)
            btn_layout.addWidget(btn_delete)

        btn_cancel = QPushButton("Отмена")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_cancel)

        layout.addLayout(btn_layout)

    def on_save(self):
        name = self.full_name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Ошибка ввода", "Введите ФИО физического лица.")
            self.full_name_input.setFocus()
            return

        try:
            if self.is_edit:
                update_person(
                    self.id_person,
                    name,
                    self.inn_input.text(),
                    self.snils_input.text(),
                    self.address_input.text(),
                    self.phone_input.text(),
                    self.email_input.text(),
                    self.passport_input.text(),
                    self.foreign_passport_input.text(),
                )
            else:
                add_person(
                    name,
                    self.inn_input.text(),
                    self.snils_input.text(),
                    self.address_input.text(),
                    self.phone_input.text(),
                    self.email_input.text(),
                    self.passport_input.text(),
                    self.foreign_passport_input.text(),
                )
            self.accept()
        except (ValueError, RuntimeError) as e:
            QMessageBox.warning(self, "Ошибка сохранения", str(e))
        except Exception as e:
            QMessageBox.critical(self, "Непредвиденная ошибка", str(e))

    def on_delete(self):
        reply = QMessageBox.question(
            self,
            "Подтверждение удаления",
            f"Удалить физическое лицо «{self.full_name_input.text().strip()}» (ID: {self.id_person})?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            delete_person(self.id_person)
            self.accept()
        except (ValueError, RuntimeError) as e:
            QMessageBox.warning(self, "Ошибка удаления", str(e))
        except Exception as e:
            QMessageBox.critical(self, "Непредвиденная ошибка", str(e))