from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QHBoxLayout,
    QLineEdit, QPushButton, QMessageBox
)
from database.queries import add_country, update_country, delete_country


class CountryForm(QDialog):
    def __init__(self, parent=None, id_country: int = None, country_name: str = ""):
        super().__init__(parent)
        self.id_country = id_country
        self.is_edit = id_country is not None

        self.setWindowTitle(
            f"Редактирование страны (ID: {id_country})" if self.is_edit else "Добавление страны"
        )
        self.setFixedSize(400, 160)

        layout = QVBoxLayout(self)
        form_layout = QFormLayout()

        # Поле ID (только для просмотра в режиме редактирования)
        if self.is_edit:
            self.id_input = QLineEdit(str(id_country))
            self.id_input.setReadOnly(True)
            self.id_input.setStyleSheet("background-color: #f0f0f0;")
            form_layout.addRow("Код страны:", self.id_input)

        # Поле названия страны (ограничение VARCHAR(50))
        self.name_input = QLineEdit(country_name)
        self.name_input.setMaxLength(50)
        self.name_input.setPlaceholderText("Например: Испания")
        form_layout.addRow("Наименование:", self.name_input)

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
            QMessageBox.warning(self, "Ошибка ввода", "Введите наименование страны.")
            self.name_input.setFocus()
            return

        try:
            if self.is_edit:
                update_country(self.id_country, name)
            else:
                add_country(name)
            self.accept()
        except (ValueError, RuntimeError) as e:
            QMessageBox.warning(self, "Ошибка сохранения", str(e))
        except Exception as e:
            QMessageBox.critical(self, "Непредвиденная ошибка", str(e))

    def on_delete(self):
        reply = QMessageBox.question(
            self,
            "Подтверждение удаления",
            f"Удалить страну «{self.name_input.text().strip()}» (ID: {self.id_country})?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            delete_country(self.id_country)
            self.accept()
        except (ValueError, RuntimeError) as e:
            QMessageBox.warning(self, "Ошибка удаления", str(e))
        except Exception as e:
            QMessageBox.critical(self, "Непредвиденная ошибка", str(e))