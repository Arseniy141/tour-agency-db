from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QHBoxLayout,
    QLineEdit, QComboBox, QPushButton, QMessageBox
)
from database.queries import (
    get_persons_list, get_tour_firms_list,
    add_manager, update_manager, delete_manager
)


class ManagerForm(QDialog):
    def __init__(self, parent=None, row_data: dict = None):
        super().__init__(parent)
        self.is_edit = row_data is not None
        self.id_manager = int(row_data["id_manager"]) if self.is_edit else None

        self.setWindowTitle(
            f"Редактирование менеджера (ID: {self.id_manager})"
            if self.is_edit
            else "Добавление менеджера"
        )
        self.setFixedSize(460, 260)

        layout = QVBoxLayout(self)
        form_layout = QFormLayout()

        if self.is_edit:
            self.id_input = QLineEdit(str(self.id_manager))
            self.id_input.setReadOnly(True)
            self.id_input.setStyleSheet("background-color: #f0f0f0;")
            form_layout.addRow("Код менеджера:", self.id_input)

        # Выпадающий список физических лиц
        self.person_combo = QComboBox()
        self._load_persons(selected_name=row_data.get("full_name", "") if self.is_edit else "")
        form_layout.addRow("Физическое лицо*:", self.person_combo)

        # Выпадающий список турфирм
        self.firm_combo = QComboBox()
        self._load_firms(selected_name=row_data.get("firm_name", "") if self.is_edit else "")
        form_layout.addRow("Турфирма*:", self.firm_combo)

        self.work_phone_input = QLineEdit(row_data.get("work_phone", "") if self.is_edit else "")
        self.work_phone_input.setMaxLength(20)
        self.work_phone_input.setPlaceholderText("+7(812)333-33-34")
        form_layout.addRow("Рабочий телефон:", self.work_phone_input)

        self.work_email_input = QLineEdit(row_data.get("work_email", "") if self.is_edit else "")
        self.work_email_input.setMaxLength(50)
        self.work_email_input.setPlaceholderText("manager@tour.ru")
        form_layout.addRow("Рабочий email:", self.work_email_input)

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

    def _load_persons(self, selected_name: str = ""):
        try:
            for p_id, p_name in get_persons_list():
                self.person_combo.addItem(p_name, p_id)
            if selected_name:
                idx = self.person_combo.findText(selected_name)
                if idx >= 0:
                    self.person_combo.setCurrentIndex(idx)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка загрузки физ. лиц", str(e))

    def _load_firms(self, selected_name: str = ""):
        try:
            for f_id, f_name in get_tour_firms_list():
                self.firm_combo.addItem(f_name, f_id)
            if selected_name:
                idx = self.firm_combo.findText(selected_name)
                if idx >= 0:
                    self.firm_combo.setCurrentIndex(idx)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка загрузки турфирм", str(e))

    def on_save(self):
        id_person = self.person_combo.currentData()
        id_tour_firm = self.firm_combo.currentData()

        if id_person is None:
            QMessageBox.warning(self, "Ошибка ввода", "Выберите физическое лицо.")
            return
        if id_tour_firm is None:
            QMessageBox.warning(self, "Ошибка ввода", "Выберите турфирму.")
            return

        try:
            if self.is_edit:
                update_manager(
                    self.id_manager,
                    id_person,
                    id_tour_firm,
                    self.work_phone_input.text(),
                    self.work_email_input.text(),
                )
            else:
                add_manager(
                    id_person,
                    id_tour_firm,
                    self.work_phone_input.text(),
                    self.work_email_input.text(),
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
            f"Удалить менеджера «{self.person_combo.currentText()}» (ID: {self.id_manager})?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            delete_manager(self.id_manager)
            self.accept()
        except (ValueError, RuntimeError) as e:
            QMessageBox.warning(self, "Ошибка удаления", str(e))
        except Exception as e:
            QMessageBox.critical(self, "Непредвиденная ошибка", str(e))