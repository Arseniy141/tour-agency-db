from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QHBoxLayout,
    QLineEdit, QComboBox, QPushButton, QMessageBox
)
from database.queries import (
    get_countries_list, add_region, update_region, delete_region
)


class RegionForm(QDialog):
    def __init__(
        self,
        parent=None,
        id_region: int = None,
        region_name: str = "",
        country_name: str = "",
    ):
        super().__init__(parent)
        self.id_region = id_region
        self.is_edit = id_region is not None

        self.setWindowTitle(
            f"Редактирование региона (ID: {id_region})" if self.is_edit else "Добавление региона"
        )
        self.setFixedSize(420, 190)

        layout = QVBoxLayout(self)
        form_layout = QFormLayout()

        if self.is_edit:
            self.id_input = QLineEdit(str(id_region))
            self.id_input.setReadOnly(True)
            self.id_input.setStyleSheet("background-color: #f0f0f0;")
            form_layout.addRow("Код региона:", self.id_input)

        self.name_input = QLineEdit(region_name)
        self.name_input.setMaxLength(50)
        self.name_input.setPlaceholderText("Например: Сочи")
        form_layout.addRow("Регион / город:", self.name_input)

        # Выпадающий список стран
        self.country_combo = QComboBox()
        self._load_countries(selected_name=country_name)
        form_layout.addRow("Страна:", self.country_combo)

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

    def _load_countries(self, selected_name: str = ""):
        try:
            countries = get_countries_list()
            for c_id, c_name in countries:
                self.country_combo.addItem(c_name, c_id)
            if selected_name:
                idx = self.country_combo.findText(selected_name)
                if idx >= 0:
                    self.country_combo.setCurrentIndex(idx)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка загрузки стран", str(e))

    def on_save(self):
        name = self.name_input.text().strip()
        id_country = self.country_combo.currentData()

        if not name:
            QMessageBox.warning(self, "Ошибка ввода", "Введите наименование региона.")
            self.name_input.setFocus()
            return
        if id_country is None:
            QMessageBox.warning(self, "Ошибка ввода", "Выберите страну из списка.")
            return

        try:
            if self.is_edit:
                update_region(self.id_region, name, id_country)
            else:
                add_region(name, id_country)
            self.accept()
        except (ValueError, RuntimeError) as e:
            QMessageBox.warning(self, "Ошибка сохранения", str(e))
        except Exception as e:
            QMessageBox.critical(self, "Непредвиденная ошибка", str(e))

    def on_delete(self):
        reply = QMessageBox.question(
            self,
            "Подтверждение удаления",
            f"Удалить регион «{self.name_input.text().strip()}» (ID: {self.id_region})?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            delete_region(self.id_region)
            self.accept()
        except (ValueError, RuntimeError) as e:
            QMessageBox.warning(self, "Ошибка удаления", str(e))
        except Exception as e:
            QMessageBox.critical(self, "Непредвиденная ошибка", str(e))