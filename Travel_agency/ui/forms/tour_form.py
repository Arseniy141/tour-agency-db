from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QTabWidget, QWidget,
    QLineEdit, QComboBox, QDateEdit, QDoubleSpinBox, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox, QLabel
)
from PyQt6.QtCore import QDate
from database.queries import (
    get_tour_by_id, get_tour_types_list, get_operators_list,
    get_directions_list, get_managers_list, get_persons_list, get_services_list,
    add_tour, update_tour, update_tour_status, delete_tour,
    get_tour_clients, add_tour_client, remove_tour_client,
    get_tour_services, add_tour_service, remove_tour_service,
)

TOUR_STATUSES = ["Черновик", "Забронирован", "Оплачен", "Отменён", "Завершён"]


class TourForm(QDialog):
    def __init__(self, parent=None, id_tour: int = None):
        super().__init__(parent)
        self.id_tour = id_tour
        self.is_edit = id_tour is not None
        self.tour_data = get_tour_by_id(id_tour) if self.is_edit else None

        self.setWindowTitle(
            f"Карточка тура (ID: {id_tour})" if self.is_edit else "Создание нового тура"
        )
        self.resize(640, 480)

        main_layout = QVBoxLayout(self)

        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)

        # Вкладка 1: Основные параметры
        self._init_main_tab()
        # Вкладка 2: Клиенты тура
        self._init_clients_tab()
        # Вкладка 3: Включённые услуги
        self._init_services_tab()

        if not self.is_edit:
            self.tabs.setTabEnabled(1, False)
            self.tabs.setTabEnabled(2, False)
            hint = QLabel("Сохраните тур, чтобы добавлять клиентов и услуги.")
            hint.setStyleSheet("color: #666; font-style: italic;")
            main_layout.addWidget(hint)

        # Нижние кнопки управления
        btn_layout = QHBoxLayout()

        btn_save = QPushButton("Сохранить параметры")
        btn_save.clicked.connect(self.on_save)
        btn_layout.addWidget(btn_save)

        if self.is_edit:
            btn_delete = QPushButton("Удалить тур")
            btn_delete.setStyleSheet("color: #b00020;")
            btn_delete.clicked.connect(self.on_delete)
            btn_layout.addWidget(btn_delete)

        btn_close = QPushButton("Закрыть")
        btn_close.clicked.connect(self.accept)
        btn_layout.addWidget(btn_close)

        main_layout.addLayout(btn_layout)

    # ---------------- Вкладка 1: Основные параметры ----------------

    def _init_main_tab(self):
        tab = QWidget()
        form = QFormLayout(tab)

        if self.is_edit:
            self.id_input = QLineEdit(str(self.id_tour))
            self.id_input.setReadOnly(True)
            self.id_input.setStyleSheet("background-color: #f0f0f0;")
            form.addRow("Код тура:", self.id_input)

        self.name_input = QLineEdit(self.tour_data["tour_name"] if self.is_edit else "")
        self.name_input.setMaxLength(100)
        self.name_input.setPlaceholderText("Например: Летний отдых в Сочи")
        form.addRow("Название тура*:", self.name_input)

        self.type_combo = QComboBox()
        self._fill_combo(self.type_combo, get_tour_types_list(), self.tour_data["id_type"] if self.is_edit else None)
        form.addRow("Тип отдыха*:", self.type_combo)

        self.operator_combo = QComboBox()
        self._fill_combo(self.operator_combo, get_operators_list(), self.tour_data["id_operator"] if self.is_edit else None)
        form.addRow("Туроператор*:", self.operator_combo)

        self.direction_combo = QComboBox()
        self._fill_combo(self.direction_combo, get_directions_list(), self.tour_data["id_direction"] if self.is_edit else None)
        form.addRow("Направление / отель*:", self.direction_combo)

        self.manager_combo = QComboBox()
        self._fill_combo(self.manager_combo, get_managers_list(), self.tour_data["id_manager"] if self.is_edit else None)
        form.addRow("Менеджер*:", self.manager_combo)

        self.start_date_edit = QDateEdit()
        self.start_date_edit.setCalendarPopup(True)
        self.start_date_edit.setDisplayFormat("yyyy-MM-dd")
        if self.is_edit:
            d = self.tour_data["start_date"]
            self.start_date_edit.setDate(QDate(d.year, d.month, d.day))
        else:
            self.start_date_edit.setDate(QDate.currentDate())
        form.addRow("Дата начала*:", self.start_date_edit)

        self.end_date_edit = QDateEdit()
        self.end_date_edit.setCalendarPopup(True)
        self.end_date_edit.setDisplayFormat("yyyy-MM-dd")
        if self.is_edit:
            d = self.tour_data["end_date"]
            self.end_date_edit.setDate(QDate(d.year, d.month, d.day))
        else:
            self.end_date_edit.setDate(QDate.currentDate().addDays(7))
        form.addRow("Дата окончания*:", self.end_date_edit)

        self.price_input = QDoubleSpinBox()
        self.price_input.setRange(0.0, 9999999.99)
        self.price_input.setDecimals(2)
        self.price_input.setSingleStep(500.0)
        self.price_input.setValue(float(self.tour_data["price_per_day"]) if self.is_edit else 5000.0)
        form.addRow("Цена за сутки*:", self.price_input)

        # Управление статусом (только в режиме редактирования)
        if self.is_edit:
            status_row = QHBoxLayout()
            self.status_combo = QComboBox()
            self.status_combo.addItems(TOUR_STATUSES)
            idx = self.status_combo.findText(self.tour_data["status"])
            if idx >= 0:
                self.status_combo.setCurrentIndex(idx)
            status_row.addWidget(self.status_combo)

            btn_status = QPushButton("Сменить статус")
            btn_status.clicked.connect(self.on_change_status)
            status_row.addWidget(btn_status)
            form.addRow("Статус тура:", status_row)

        self.tabs.addTab(tab, "Основные параметры")

    def _fill_combo(self, combo: QComboBox, items: list, selected_id=None):
        for item_id, label in items:
            combo.addItem(str(label), item_id)
        if selected_id is not None:
            idx = combo.findData(selected_id)
            if idx >= 0:
                combo.setCurrentIndex(idx)

    # ---------------- Вкладка 2: Клиенты тура ----------------

    def _init_clients_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        add_bar = QHBoxLayout()
        self.client_combo = QComboBox()
        self._fill_combo(self.client_combo, get_persons_list())
        add_bar.addWidget(self.client_combo, stretch=1)

        btn_add_client = QPushButton("➕ Записать клиента")
        btn_add_client.clicked.connect(self.on_add_client)
        add_bar.addWidget(btn_add_client)

        btn_del_client = QPushButton("❌ Снять бронь")
        btn_del_client.clicked.connect(self.on_remove_client)
        add_bar.addWidget(btn_del_client)

        layout.addLayout(add_bar)

        self.clients_table = QTableWidget()
        self.clients_table.setColumnCount(4)
        self.clients_table.setHorizontalHeaderLabels(["ID", "ФИО", "Телефон", "Email"])
        self.clients_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.clients_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.clients_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        layout.addWidget(self.clients_table)

        self.tabs.addTab(tab, "Клиенты тура")
        if self.is_edit:
            self._refresh_clients_table()

    def _refresh_clients_table(self):
        rows = get_tour_clients(self.id_tour)
        self.clients_table.setRowCount(len(rows))
        for r_idx, row in enumerate(rows):
            for c_idx, val in enumerate(row):
                self.clients_table.setItem(r_idx, c_idx, QTableWidgetItem("" if val is None else str(val)))

    def on_add_client(self):
        id_person = self.client_combo.currentData()
        if id_person is None:
            return
        try:
            add_tour_client(self.id_tour, id_person)
            self._refresh_clients_table()
        except (ValueError, RuntimeError) as e:
            QMessageBox.warning(self, "Ошибка бронирования", str(e))

    def on_remove_client(self):
        row_idx = self.clients_table.currentRow()
        if row_idx < 0:
            QMessageBox.warning(self, "Внимание", "Выберите клиента в таблице.")
            return
        id_person = int(self.clients_table.item(row_idx, 0).text())
        full_name = self.clients_table.item(row_idx, 1).text()
        reply = QMessageBox.question(
            self,
            "Подтверждение",
            f"Снять бронь клиента «{full_name}» с этого тура?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                remove_tour_client(self.id_tour, id_person)
                self._refresh_clients_table()
            except (ValueError, RuntimeError) as e:
                QMessageBox.warning(self, "Ошибка", str(e))

    # ---------------- Вкладка 3: Включённые услуги ----------------

    def _init_services_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        add_bar = QHBoxLayout()
        self.service_combo = QComboBox()
        self._fill_combo(self.service_combo, get_services_list())
        add_bar.addWidget(self.service_combo, stretch=1)

        btn_add_srv = QPushButton("➕ Добавить услугу")
        btn_add_srv.clicked.connect(self.on_add_service)
        add_bar.addWidget(btn_add_srv)

        btn_del_srv = QPushButton("❌ Убрать услугу")
        btn_del_srv.clicked.connect(self.on_remove_service)
        add_bar.addWidget(btn_del_srv)

        layout.addLayout(add_bar)

        self.services_table = QTableWidget()
        self.services_table.setColumnCount(3)
        self.services_table.setHorizontalHeaderLabels(["ID", "Услуга", "Описание"])
        self.services_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.services_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.services_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        layout.addWidget(self.services_table)

        self.tabs.addTab(tab, "Включённые услуги")
        if self.is_edit:
            self._refresh_services_table()

    def _refresh_services_table(self):
        rows = get_tour_services(self.id_tour)
        self.services_table.setRowCount(len(rows))
        for r_idx, row in enumerate(rows):
            for c_idx, val in enumerate(row):
                self.services_table.setItem(r_idx, c_idx, QTableWidgetItem("" if val is None else str(val)))

    def on_add_service(self):
        id_service = self.service_combo.currentData()
        if id_service is None:
            return
        try:
            add_tour_service(self.id_tour, id_service)
            self._refresh_services_table()
        except (ValueError, RuntimeError) as e:
            QMessageBox.warning(self, "Ошибка добавления услуги", str(e))

    def on_remove_service(self):
        row_idx = self.services_table.currentRow()
        if row_idx < 0:
            QMessageBox.warning(self, "Внимание", "Выберите услугу в таблице.")
            return
        id_service = int(self.services_table.item(row_idx, 0).text())
        service_name = self.services_table.item(row_idx, 1).text()
        reply = QMessageBox.question(
            self,
            "Подтверждение",
            f"Убрать услугу «{service_name}» из этого тура?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                remove_tour_service(self.id_tour, id_service)
                self._refresh_services_table()
            except (ValueError, RuntimeError) as e:
                QMessageBox.warning(self, "Ошибка", str(e))

    # ---------------- Действия с туром ----------------

    def on_save(self):
        name = self.name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Ошибка ввода", "Введите название тура.")
            self.name_input.setFocus()
            return

        start_date = self.start_date_edit.date().toPyDate()
        end_date = self.end_date_edit.date().toPyDate()
        price = self.price_input.value()

        try:
            if self.is_edit:
                update_tour(
                    self.id_tour,
                    name,
                    start_date,
                    end_date,
                    price,
                    self.type_combo.currentData(),
                    self.operator_combo.currentData(),
                    self.direction_combo.currentData(),
                    self.manager_combo.currentData(),
                )
                QMessageBox.information(self, "Успех", "Параметры тура обновлены.")
            else:
                add_tour(
                    name,
                    start_date,
                    end_date,
                    price,
                    self.type_combo.currentData(),
                    self.operator_combo.currentData(),
                    self.direction_combo.currentData(),
                    self.manager_combo.currentData(),
                )
                self.accept()
        except (ValueError, RuntimeError) as e:
            QMessageBox.warning(self, "Ошибка сохранения", str(e))
        except Exception as e:
            QMessageBox.critical(self, "Непредвиденная ошибка", str(e))

    def on_change_status(self):
        new_status = self.status_combo.currentText()
        try:
            update_tour_status(self.id_tour, new_status)
            self.tour_data["status"] = new_status
            QMessageBox.information(self, "Статус обновлён", f"Новый статус тура: «{new_status}».")
        except (ValueError, RuntimeError) as e:
            # Возвращаем в списке прежний статус, если триггер заблокировал переход
            idx = self.status_combo.findText(self.tour_data["status"])
            if idx >= 0:
                self.status_combo.setCurrentIndex(idx)
            QMessageBox.warning(self, "Переход статуса запрещён", str(e))

    def on_delete(self):
        reply = QMessageBox.question(
            self,
            "Подтверждение удаления",
            f"Удалить тур «{self.name_input.text().strip()}» (ID: {self.id_tour})?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            delete_tour(self.id_tour)
            self.accept()
        except (ValueError, RuntimeError) as e:
            QMessageBox.warning(self, "Ошибка удаления", str(e))
        except Exception as e:
            QMessageBox.critical(self, "Непредвиденная ошибка", str(e))