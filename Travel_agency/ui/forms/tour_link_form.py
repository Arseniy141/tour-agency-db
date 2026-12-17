from PyQt6.QtWidgets import (
    QDialog, QFormLayout, QComboBox, QPushButton, QHBoxLayout, QMessageBox
)
from database.queries import (
    get_tours_list, get_persons_list, get_services_list,
    add_tour_client, add_tour_service
)


class TourClientForm(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Записать клиента на тур")
        self.setMinimumWidth(420)

        layout = QFormLayout(self)

        self.tour_combo = QComboBox()
        for tid, label in get_tours_list():
            self.tour_combo.addItem(str(label), tid)
        layout.addRow("Тур*:", self.tour_combo)

        self.person_combo = QComboBox()
        for pid, label in get_persons_list():
            self.person_combo.addItem(str(label), pid)
        layout.addRow("Клиент*:", self.person_combo)

        btns = QHBoxLayout()
        btn_save = QPushButton("Записать")
        btn_save.clicked.connect(self.on_save)
        btn_cancel = QPushButton("Отмена")
        btn_cancel.clicked.connect(self.reject)
        btns.addWidget(btn_save)
        btns.addWidget(btn_cancel)
        layout.addRow(btns)

    def on_save(self):
        id_tour = self.tour_combo.currentData()
        id_person = self.person_combo.currentData()
        try:
            add_tour_client(id_tour, id_person)
            self.accept()
        except (ValueError, RuntimeError) as e:
            QMessageBox.warning(self, "Ошибка бронирования", str(e))


class TourServiceForm(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Добавить услугу в тур")
        self.setMinimumWidth(420)

        layout = QFormLayout(self)

        self.tour_combo = QComboBox()
        for tid, label in get_tours_list():
            self.tour_combo.addItem(str(label), tid)
        layout.addRow("Тур*:", self.tour_combo)

        self.service_combo = QComboBox()
        for sid, label in get_services_list():
            self.service_combo.addItem(str(label), sid)
        layout.addRow("Услуга*:", self.service_combo)

        btns = QHBoxLayout()
        btn_save = QPushButton("Добавить")
        btn_save.clicked.connect(self.on_save)
        btn_cancel = QPushButton("Отмена")
        btn_cancel.clicked.connect(self.reject)
        btns.addWidget(btn_save)
        btns.addWidget(btn_cancel)
        layout.addRow(btns)

    def on_save(self):
        id_tour = self.tour_combo.currentData()
        id_service = self.service_combo.currentData()
        try:
            add_tour_service(id_tour, id_service)
            self.accept()
        except (ValueError, RuntimeError) as e:
            QMessageBox.warning(self, "Ошибка добавления услуги", str(e))