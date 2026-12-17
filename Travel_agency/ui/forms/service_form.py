from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QHBoxLayout,
    QLineEdit, QTextEdit, QPushButton, QMessageBox
)
from database.queries import add_service, update_service, delete_service


class ServiceForm(QDialog):
    def __init__(self, parent=None, row_data: dict = None):
        super().__init__(parent)
        self.is_edit = row_data is not None
        self.id_service = int(row_data["id_service"]) if self.is_edit else None

        self.setWindowTitle(
            f"Редактирование услуги (ID: {self.id_service})"
            if self.is_edit
            else "Добавление услуги"
        )
        self.setFixedSize(440, 260)

        layout = QVBoxLayout(self)
        form_layout = QFormLayout()

        if self.is_edit:
            self.id_input = QLineEdit(str(self.id_service))
            self.id_input.setReadOnly(True)
            self.id_input.setStyleSheet("background-color: #f0f0f0;")
            form_layout.addRow("Код услуги:", self.id_input)

        self.name_input = QLineEdit(row_data.get("service_name", "") if self.is_edit else "")
        self.name_input.setMaxLength(100)
        self.name_input.setPlaceholderText("Например: VIP-трансфер")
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
            QMessageBox.warning(self, "Ошибка ввода", "Введите наименование услуги.")
            self.name_input.setFocus()
            return

        try:
            if self.is_edit:
                update_service(self.id_service, name, self.desc_input.toPlainText())
            else:
                add_service(name, self.desc_input.toPlainText())
            self.accept()
        except (ValueError, RuntimeError) as e:
            QMessageBox.warning(self, "Ошибка сохранения", str(e))
        except Exception as e:
            QMessageBox.critical(self, "Непредвиденная ошибка", str(e))

    def on_delete(self):
        reply = QMessageBox.question(
            self,
            "Подтверждение удаления",
            f"Удалить услугу «{self.name_input.text().strip()}» (ID: {self.id_service})?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            delete_service(self.id_service)
            self.accept()
        except (ValueError, RuntimeError) as e:
            QMessageBox.warning(self, "Ошибка удаления", str(e))
        except Exception as e:
            QMessageBox.critical(self, "Непредвиденная ошибка", str(e))