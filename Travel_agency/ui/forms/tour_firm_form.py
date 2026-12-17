from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QHBoxLayout,
    QLineEdit, QPushButton, QMessageBox
)
from database.queries import add_tour_firm, update_tour_firm, delete_tour_firm


class TourFirmForm(QDialog):
    def __init__(self, parent=None, row_data: dict = None):
        super().__init__(parent)
        self.is_edit = row_data is not None
        self.id_tour_firm = int(row_data["id_tour_firm"]) if self.is_edit else None

        self.setWindowTitle(
            f"Редактирование турфирмы (ID: {self.id_tour_firm})"
            if self.is_edit
            else "Добавление турфирмы"
        )
        self.setFixedSize(460, 310)

        layout = QVBoxLayout(self)
        form_layout = QFormLayout()

        if self.is_edit:
            self.id_input = QLineEdit(str(self.id_tour_firm))
            self.id_input.setReadOnly(True)
            self.id_input.setStyleSheet("background-color: #f0f0f0;")
            form_layout.addRow("Код турфирмы:", self.id_input)

        self.name_input = QLineEdit(row_data.get("firm_name", "") if self.is_edit else "")
        self.name_input.setMaxLength(100)
        self.name_input.setPlaceholderText("Например: Интурист")
        form_layout.addRow("Наименование*:", self.name_input)

        self.address_input = QLineEdit(row_data.get("address", "") if self.is_edit else "")
        self.address_input.setMaxLength(100)
        form_layout.addRow("Адрес:", self.address_input)

        self.phone_input = QLineEdit(row_data.get("phone", "") if self.is_edit else "")
        self.phone_input.setMaxLength(20)
        form_layout.addRow("Телефон:", self.phone_input)

        self.contact_input = QLineEdit(row_data.get("contact_person", "") if self.is_edit else "")
        self.contact_input.setMaxLength(50)
        form_layout.addRow("Контактное лицо:", self.contact_input)

        self.email_input = QLineEdit(row_data.get("email", "") if self.is_edit else "")
        self.email_input.setMaxLength(50)
        form_layout.addRow("Email:", self.email_input)

        self.web_input = QLineEdit(row_data.get("web", "") if self.is_edit else "")
        self.web_input.setMaxLength(50)
        form_layout.addRow("Сайт (Web):", self.web_input)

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
        name = self.name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Ошибка ввода", "Введите наименование турфирмы.")
            self.name_input.setFocus()
            return

        try:
            if self.is_edit:
                update_tour_firm(
                    self.id_tour_firm,
                    name,
                    self.address_input.text(),
                    self.phone_input.text(),
                    self.contact_input.text(),
                    self.email_input.text(),
                    self.web_input.text(),
                )
            else:
                add_tour_firm(
                    name,
                    self.address_input.text(),
                    self.phone_input.text(),
                    self.contact_input.text(),
                    self.email_input.text(),
                    self.web_input.text(),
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
            f"Удалить турфирму «{self.name_input.text().strip()}» (ID: {self.id_tour_firm})?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            delete_tour_firm(self.id_tour_firm)
            self.accept()
        except (ValueError, RuntimeError) as e:
            QMessageBox.warning(self, "Ошибка удаления", str(e))
        except Exception as e:
            QMessageBox.critical(self, "Непредвиденная ошибка", str(e))