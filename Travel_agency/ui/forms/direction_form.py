from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QHBoxLayout,
    QLineEdit, QTextEdit, QSpinBox, QComboBox, QPushButton, QMessageBox
)
from database.queries import (
    get_regions_list, add_direction, update_direction, delete_direction
)


class DirectionForm(QDialog):
    def __init__(self, parent=None, row_data: dict = None):
        super().__init__(parent)
        self.is_edit = row_data is not None
        self.id_direction = int(row_data["id_direction"]) if self.is_edit else None

        self.setWindowTitle(
            f"Редактирование направления (ID: {self.id_direction})"
            if self.is_edit
            else "Добавление направления / отеля"
        )
        self.setFixedSize(480, 440)

        layout = QVBoxLayout(self)
        form_layout = QFormLayout()

        if self.is_edit:
            self.id_input = QLineEdit(str(self.id_direction))
            self.id_input.setReadOnly(True)
            self.id_input.setStyleSheet("background-color: #f0f0f0;")
            form_layout.addRow("Код направления:", self.id_input)

        self.name_input = QLineEdit(row_data.get("direction_name", "") if self.is_edit else "")
        self.name_input.setMaxLength(100)
        self.name_input.setPlaceholderText("Например: Отель Rixos")
        form_layout.addRow("Наименование*:", self.name_input)

        self.region_combo = QComboBox()
        self._load_regions(selected_name=row_data.get("region_name", "") if self.is_edit else "")
        form_layout.addRow("Регион*:", self.region_combo)

        self.stars_input = QSpinBox()
        self.stars_input.setRange(1, 5)
        if self.is_edit and row_data.get("stars"):
            self.stars_input.setValue(int(row_data["stars"]))
        else:
            self.stars_input.setValue(4)
        form_layout.addRow("Количество звёзд:", self.stars_input)

        self.address_input = QLineEdit(row_data.get("address", "") if self.is_edit else "")
        self.address_input.setMaxLength(100)
        form_layout.addRow("Адрес:", self.address_input)

        self.phone_input = QLineEdit(row_data.get("phone", "") if self.is_edit else "")
        self.phone_input.setMaxLength(20)
        form_layout.addRow("Телефон:", self.phone_input)

        self.email_input = QLineEdit(row_data.get("email", "") if self.is_edit else "")
        self.email_input.setMaxLength(50)
        form_layout.addRow("Email:", self.email_input)

        self.contact_input = QLineEdit(row_data.get("contact_person", "") if self.is_edit else "")
        self.contact_input.setMaxLength(50)
        form_layout.addRow("Контактное лицо:", self.contact_input)

        self.desc_input = QTextEdit()
        self.desc_input.setFixedHeight(80)
        if self.is_edit:
            self.desc_input.setPlainText(row_data.get("description", ""))
        form_layout.addRow("Описание:", self.desc_input)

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
            QMessageBox.warning(self, "Ошибка ввода", "Введите наименование направления.")
            self.name_input.setFocus()
            return
        if id_region is None:
            QMessageBox.warning(self, "Ошибка ввода", "Выберите регион из списка.")
            return

        try:
            if self.is_edit:
                update_direction(
                    self.id_direction,
                    name,
                    self.address_input.text(),
                    self.phone_input.text(),
                    self.desc_input.toPlainText(),
                    self.email_input.text(),
                    self.contact_input.text(),
                    self.stars_input.value(),
                    id_region,
                )
            else:
                add_direction(
                    name,
                    self.address_input.text(),
                    self.phone_input.text(),
                    self.desc_input.toPlainText(),
                    self.email_input.text(),
                    self.contact_input.text(),
                    self.stars_input.value(),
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
            f"Удалить направление «{self.name_input.text().strip()}» (ID: {self.id_direction})?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            delete_direction(self.id_direction)
            self.accept()
        except (ValueError, RuntimeError) as e:
            QMessageBox.warning(self, "Ошибка удаления", str(e))
        except Exception as e:
            QMessageBox.critical(self, "Непредвиденная ошибка", str(e))