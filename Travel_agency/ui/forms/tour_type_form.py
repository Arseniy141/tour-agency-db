from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QHBoxLayout,
    QLineEdit, QTextEdit, QPushButton, QMessageBox
)
from database.queries import add_tour_type, update_tour_type, delete_tour_type


class TourTypeForm(QDialog):
    def __init__(self, parent=None, row_data: dict = None):
        super().__init__(parent)
        self.is_edit = row_data is not None
        self.id_type = int(row_data["id_type"]) if self.is_edit else None

        self.setWindowTitle(
            f"Редактирование типа тура (ID: {self.id_type})"
            if self.is_edit
            else "Добавление типа тура"
        )
        self.setFixedSize(440, 260)

        layout = QVBoxLayout(self)
        form_layout = QFormLayout()

        if self.is_edit:
            self.id_input = QLineEdit(str(self.id_type))
            self.id_input.setReadOnly(True)
            self.id_input.setStyleSheet("background-color: #f0f0f0;")
            form_layout.addRow("Код типа:", self.id_input)

        self.name_input = QLineEdit(row_data.get("type_name", "") if self.is_edit else "")
        self.name_input.setMaxLength(50)
        self.name_input.setPlaceholderText("Например: Круиз")
        form_layout.addRow("Наименование*:", self.name_input)

        self.desc_input = QTextEdit()
        self.desc_input.setFixedHeight(90)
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

    def on_save(self):
        name = self.name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Ошибка ввода", "Введите наименование типа тура.")
            self.name_input.setFocus()
            return

        try:
            if self.is_edit:
                update_tour_type(self.id_type, name, self.desc_input.toPlainText())
            else:
                add_tour_type(name, self.desc_input.toPlainText())
            self.accept()
        except (ValueError, RuntimeError) as e:
            QMessageBox.warning(self, "Ошибка сохранения", str(e))
        except Exception as e:
            QMessageBox.critical(self, "Непредвиденная ошибка", str(e))

    def on_delete(self):
        reply = QMessageBox.question(
            self,
            "Подтверждение удаления",
            f"Удалить тип тура «{self.name_input.text().strip()}» (ID: {self.id_type})?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            delete_tour_type(self.id_type)
            self.accept()
        except (ValueError, RuntimeError) as e:
            QMessageBox.warning(self, "Ошибка удаления", str(e))
        except Exception as e:
            QMessageBox.critical(self, "Непредвиденная ошибка", str(e))