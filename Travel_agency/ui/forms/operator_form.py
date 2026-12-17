from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QHBoxLayout,
    QLineEdit, QComboBox, QPushButton, QMessageBox
)
from database.queries import (
    get_regions_list, add_operator, update_operator, delete_operator
)


class OperatorForm(QDialog):
    def __init__(self, parent=None, row_data: dict = None):
        super().__init__(parent)
        self.is_edit = row_data is not None
        self.id_operator = int(row_data["id_operator"]) if self.is_edit else None

        self.setWindowTitle(
            f"Редактирование туроператора (ID: {self.id_operator})"
            if self.is_edit
            else "Добавление туроператора"
        )
        self.setFixedSize(460, 340)

        layout = QVBoxLayout(self)
        form_layout = QFormLayout()

        if self.is_edit:
            self.id_input = QLineEdit(str(self.id_operator))
            self.id_input.setReadOnly(True)
            self.id_input.setStyleSheet("background-color: #f0f0f0;")
            form_layout.addRow("Код оператора:", self.id_input)

        self.name_input = QLineEdit(row_data.get("operator_name", "") if self.is_edit else "")
        self.name_input.setMaxLength(100)
        self.name_input.setPlaceholderText("Например: Корал Тревел")
        form_layout.addRow("Наименование*:", self.name_input)

        self.region_combo = QComboBox()
        self._load_regions(selected_name=row_data.get("region_name", "") if self.is_edit else "")
        form_layout.addRow("Регион*:", self.region_combo)

        self.address_input = QLineEdit(row_data.get("address", "") if self.is_edit else "")
        self.address_input.setMaxLength(100)
        form_layout.addRow("Адрес:", self.address_input)

        self.phone_input = QLineEdit(row_data.get("phone", "") if self.is_edit else "")
        self.phone_input.setMaxLength(20)
        form_layout.addRow("Телефон:", self.phone_input)

        self.email_input = QLineEdit(row_data.get("email", "") if self.is_edit else "")
        self.email_input.setMaxLength(50)
        form_layout.addRow("Email:", self.email_input)

        self.web_input = QLineEdit(row_data.get("web", "") if self.is_edit else "")
        self.web_input.setMaxLength(50)
        form_layout.addRow("Сайт (Web):", self.web_input)

        self.contact_input = QLineEdit(row_data.get("contact_person", "") if self.is_edit else "")
        self.contact_input.setMaxLength(50)
        form_layout.addRow("Контактное лицо:", self.contact_input)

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

    def _load_regions(self, selected_name: str = ""):
        try:
            regions = get_regions_list()
            for r_id, r_name in regions:
                self.region_combo.addItem(r_name, r_id)
            if selected_name:
                idx = self.region_combo.findText(selected_name)
                if idx >= 0:
                    self.region_combo.setCurrentIndex(idx)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка загрузки регионов", str(e))

    def on_save(self):
        name = self.name_input.text().strip()
        id_region = self.region_combo.currentData()

        if not name:
            QMessageBox.warning(self, "Ошибка ввода", "Введите наименование туроператора.")
            self.name_input.setFocus()
            return
        if id_region is None:
            QMessageBox.warning(self, "Ошибка ввода", "Выберите регион из списка.")
            return

        try:
            if self.is_edit:
                update_operator(
                    self.id_operator,
                    name,
                    self.address_input.text(),
                    self.phone_input.text(),
                    self.email_input.text(),
                    self.web_input.text(),
                    self.contact_input.text(),
                    id_region,
                )
            else:
                add_operator(
                    name,
                    self.address_input.text(),
                    self.phone_input.text(),
                    self.email_input.text(),
                    self.web_input.text(),
                    self.contact_input.text(),
                    id_region,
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
            f"Удалить туроператора «{self.name_input.text().strip()}» (ID: {self.id_operator})?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            delete_operator(self.id_operator)
            self.accept()
        except (ValueError, RuntimeError) as e:
            QMessageBox.warning(self, "Ошибка удаления", str(e))
        except Exception as e:
            QMessageBox.critical(self, "Непредвиденная ошибка", str(e))