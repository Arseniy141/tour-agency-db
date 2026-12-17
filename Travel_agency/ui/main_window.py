from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QGridLayout,
    QTreeWidget, QTreeWidgetItem, QTableWidget, QTableWidgetItem,
    QHeaderView, QToolBar, QMessageBox, QMenu, QStatusBar,
    QLineEdit, QComboBox, QDoubleSpinBox, QPushButton, QLabel, QGroupBox
)
from PyQt6.QtGui import QAction
from PyQt6.QtCore import Qt
from database.queries import (
    fetch_table_data, fetch_filtered_tours,
    get_countries_list, get_tour_types_list, get_managers_list, get_services_list,
    delete_country, delete_region, delete_direction, delete_operator,
    delete_tour_type, delete_service, delete_person, delete_tour_firm,
    delete_manager, delete_tour, remove_tour_client, remove_tour_service
)
from ui.forms.country_form import CountryForm
from ui.forms.region_form import RegionForm
from ui.forms.direction_form import DirectionForm
from ui.forms.operator_form import OperatorForm
from ui.forms.tour_type_form import TourTypeForm
from ui.forms.service_form import ServiceForm
from ui.forms.person_form import PersonForm
from ui.forms.tour_firm_form import TourFirmForm
from ui.forms.manager_form import ManagerForm
from ui.forms.tour_form import TourForm
from ui.forms.reports_window import ReportsWindow
from ui.forms.tour_link_form import TourClientForm, TourServiceForm

from ui.forms.user_management_forms import (
    NewAccountDialog, ChangePasswordDialog, DeleteAccountDialog
)


# Карта соответствия: Название в дереве -> логическое имя таблицы/представления
TREE_STRUCTURE = {
    "Оперативная работа": [
        ("Туры", "tours"),
        ("Клиенты туров (бронирования)", "tour_clients"),
        ("Услуги туров", "tour_services"),
    ],
    "Справочники": [
        ("Страны", "countries"),
        ("Регионы / города", "regions"),
        ("Направления / отели", "directions"),
        ("Туроператоры", "operators"),
        ("Типы туров", "tour_types"),
        ("Услуги", "services"),
        ("Физические лица", "persons"),
        ("Турфирмы", "tour_firms"),
        ("Менеджеры", "managers"),
    ],
}

# Подмена источника чтения: для таблицы 'tours' выводим данные из 'v_tours_full'
DISPLAY_SOURCE = {
    "tours": "v_tours_full",
    "tour_clients": "v_clients_tours",
    "tour_services": "v_tour_services",
}

ROLE_EDITABLE_TABLES = {
    "Администратор": None,  # доступ ко всем таблицам
    "Менеджер по работе с клиентами": {
        "tours", "tour_clients", "tour_services", "persons",
    },
    "Менеджер по работе с направлениями и туроператорами": {
        "countries", "regions", "directions", "operators", "tour_types", "services",
    },
    "Администрация": {
        "managers", "tour_firms",
    },
}

# Русские заголовки для колонок (остальные отобразятся как в БД)
COLUMN_LABELS = {
    "id_tour": "ID",
    "tour_name": "Название тура",
    "type_name": "Тип отдыха",
    "operator_name": "Туроператор",
    "direction_name": "Направление / Отель",
    "country_name": "Страна",
    "region_name": "Регион",
    "start_date": "Дата начала",
    "end_date": "Дата окончания",
    "price_per_day": "Цена/сутки",
    "status": "Статус",
    "manager_name": "Менеджер",
    "clients_count": "Клиентов",
    "total_revenue": "Стоимость",
    "inn": "ИНН",
    "snils": "СНИЛС",
    "address": "Адрес",
    "phone": "Телефон",
    "email": "Email",
    "passport": "Паспорт",
    "foreign_passport": "Загранпаспорт",
    "id_country": "Код страны",
    "id_region": "Код региона",
    "id_direction": "Код направления",
    "stars": "Звёзды",
    "contact_person": "Контактное лицо",
    "description": "Описание",
    "id_operator": "Код оператора",
    "web": "Сайт",
    "id_type": "Код типа",
    "id_service": "Код услуги",
    "service_name": "Наименование услуги",
    "id_tour_firm": "Код турфирмы",
    "firm_name": "Наименование турфирмы",
    "id_person": "Код физ. лица",
    "full_name": "ФИО",
    "id_manager": "Код менеджера",
    "work_phone": "Рабочий телефон",
    "work_email": "Рабочий email",
    "id_log": "ID записи",
    "event_time": "Дата и время",
    "db_user": "Пользователь БД",
    "table_name": "Таблица",
    "operation": "Операция",
    "details": "Подробности",
}


class MainWindow(QMainWindow):
    def __init__(self, role: str, login: str = "admin"):
        super().__init__()
        self.role = role
        self.login = login
        self.current_table = None
        self.current_columns = []

        self.setWindowTitle(f"ИС Сеть туристических фирм — [{self.login}: {self.role}]")
        self.resize(1250, 680)

        self._init_menubar()
        self._init_toolbar()
        self._init_ui()
        self._apply_role_permissions()

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)

        self.current_table = "tours"
        self.load_table("tours")

    def _init_menubar(self):
        if self.role != "Администратор":
            return

        menubar = self.menuBar()
        users_menu = menubar.addMenu("Пользователи")

        act_new = QAction("Добавить пользователя", self)
        act_new.triggered.connect(lambda: NewAccountDialog(self).exec())

        act_pwd = QAction("Изменить пароль", self)
        act_pwd.triggered.connect(lambda: ChangePasswordDialog(self).exec())

        act_del = QAction("Удалить пользователя", self)
        act_del.triggered.connect(lambda: DeleteAccountDialog(self.login, self).exec())

        users_menu.addAction(act_new)
        users_menu.addAction(act_pwd)
        users_menu.addAction(act_del)

    def _init_toolbar(self):
        toolbar = QToolBar("Панель управления")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        self.act_add = QAction("➕ Добавить", self)
        self.act_add.setToolTip("Добавить новую запись в текущую таблицу")
        self.act_add.triggered.connect(self.on_add_clicked)

        self.act_edit = QAction("✏️ Редактировать", self)
        self.act_edit.setToolTip("Редактировать выбранную запись")
        self.act_edit.triggered.connect(self.on_edit_clicked)

        self.act_delete = QAction("❌ Удалить", self)
        self.act_delete.setToolTip("Удалить выбранную запись")
        self.act_delete.triggered.connect(self.on_delete_clicked)

        self.act_refresh = QAction("🔄 Обновить", self)
        self.act_refresh.setToolTip("Обновить данные из базы")
        self.act_refresh.triggered.connect(self.refresh_current_table)

        self.act_reports = QAction("📊 Отчеты", self)
        self.act_reports.setToolTip("Открыть модуль аналитических отчетов")
        self.act_reports.triggered.connect(self.on_reports_clicked)

        self.act_exit = QAction("🚪 Выход", self)
        self.act_exit.triggered.connect(self.close)

        toolbar.addAction(self.act_add)
        toolbar.addAction(self.act_edit)
        toolbar.addAction(self.act_delete)
        toolbar.addSeparator()
        toolbar.addAction(self.act_refresh)
        toolbar.addAction(self.act_reports)
        toolbar.addSeparator()
        toolbar.addAction(self.act_exit)

    def _init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)

        # Левое дерево навигации
        self.tree = QTreeWidget()
        self.tree.setHeaderLabel("Разделы базы данных")
        self.tree.setFixedWidth(260)

        for section_name, items in TREE_STRUCTURE.items():
            parent = QTreeWidgetItem(self.tree, [section_name])
            for label, db_name in items:
                child = QTreeWidgetItem(parent, [label])
                child.setData(0, Qt.ItemDataRole.UserRole, db_name)
            parent.setExpanded(True)

        if self.role == "Администратор":
            sec_item = QTreeWidgetItem(self.tree, ["Безопасность"])
            log_item = QTreeWidgetItem(sec_item, ["Журнал аудита"])
            log_item.setData(0, Qt.ItemDataRole.UserRole, "audit_log")
            sec_item.setExpanded(True)

        self.tree.itemClicked.connect(self.on_tree_item_clicked)
        layout.addWidget(self.tree)

        # Правая таблица данных
        self.table = QTableWidget()
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)

        # Контекстное меню для сортировки (правый клик)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.show_table_context_menu)
        self.table.cellDoubleClicked.connect(lambda r, c: self.on_edit_clicked())
        # Правая часть: поиск + фильтры туров + таблица
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)

        # 1) Универсальная строка быстрого поиска
        search_bar = QHBoxLayout()
        search_bar.addWidget(QLabel("Поиск по таблице:"))
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Введите текст для поиска по всем столбцам...")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self.apply_text_search)
        search_bar.addWidget(self.search_input)
        right_layout.addLayout(search_bar)

        # 2) Панель фильтров для туров (показывается только в разделах туров)
        self.tour_filters_box = self._create_tour_filters_panel()
        self.tour_filters_box.setVisible(False)
        right_layout.addWidget(self.tour_filters_box)

        # 3) Таблица данных (ваша существующая настройка self.table)
        right_layout.addWidget(self.table)

        layout.addWidget(right_panel, stretch=1)

    def _apply_role_permissions(self):
        """Настраивает общие права панели инструментов для роли."""
        can_view_reports = self.role in ("Администратор", "Администрация")
        self.act_reports.setEnabled(can_view_reports)

    def on_tree_item_clicked(self, item: QTreeWidgetItem, column: int):
        db_name = item.data(0, Qt.ItemDataRole.UserRole)
        if not db_name:
            return
        self.current_table = db_name
        self.load_table(db_name)

    def load_table(self, table_name: str, order_by: str = None, direction: str = "ASC"):
        try:
            source_name = DISPLAY_SOURCE.get(table_name, table_name)
            is_tours_section = table_name in ("tours", "v_tours_full")
            self.tour_filters_box.setVisible(is_tours_section)

            if is_tours_section:
                columns, rows = fetch_filtered_tours(
                    id_country=self.f_country.currentData(),
                    id_type=self.f_type.currentData(),
                    status=self.f_status.currentData(),
                    start_month=self.f_month.currentData(),
                    id_service=self.f_service.currentData(),
                    id_manager=self.f_manager.currentData(),
                    price_from=self.f_price_from.value(),
                    price_to=self.f_price_to.value(),
                    order_by=order_by,
                    direction=direction,
                )
            else:
                columns, rows = fetch_table_data(
                    source_name,
                    order_by=order_by,
                    direction=direction,
                )

            self.current_columns = columns

            self.table.clear()
            self.table.setColumnCount(len(columns))
            self.table.setRowCount(len(rows))

            headers = [COLUMN_LABELS.get(col, col) for col in columns]
            self.table.setHorizontalHeaderLabels(headers)

            for r_idx, row in enumerate(rows):
                for c_idx, val in enumerate(row):
                    text = "" if val is None else str(val)
                    self.table.setItem(r_idx, c_idx, QTableWidgetItem(text))

            if self.search_input.text().strip():
                self.apply_text_search(self.search_input.text())

            is_readonly = table_name.startswith("v_") or table_name == "audit_log"
            is_link_table = table_name in ("tour_clients", "tour_services")

            allowed_tables = ROLE_EDITABLE_TABLES.get(self.role, set())
            has_table_access = (allowed_tables is None) or (table_name in allowed_tables)
            can_modify = has_table_access and not is_readonly

            self.act_add.setEnabled(can_modify)
            self.act_edit.setEnabled(can_modify and not is_link_table)
            self.act_delete.setEnabled(can_modify)

            self.status_bar.showMessage(
                f"Роль: {self.role} | Раздел: {table_name} (источник: project.{source_name}) | Записей: {len(rows)}"
            )
        except Exception as e:
            QMessageBox.critical(self, "Ошибка загрузки данных", str(e))

    def refresh_current_table(self):
        if self.current_table:
            self.load_table(self.current_table)

    def show_table_context_menu(self, pos):
        if not self.current_table or self.table.columnCount() == 0:
            return
        col_idx = self.table.columnAt(pos.x())
        if col_idx < 0:
            return
        col_name = self.current_columns[col_idx]
        col_label = COLUMN_LABELS.get(col_name, col_name)

        menu = QMenu(self)
        act_asc = menu.addAction(f"Сортировать '{col_label}' по возрастанию (ASC)")
        act_desc = menu.addAction(f"Сортировать '{col_label}' по убыванию (DESC)")

        action = menu.exec(self.table.viewport().mapToGlobal(pos))
        if action == act_asc:
            self.load_table(self.current_table, order_by=col_name, direction="ASC")
        elif action == act_desc:
            self.load_table(self.current_table, order_by=col_name, direction="DESC")

    # Заглушки для следующего этапа
    def _get_selected_row_dict(self):
        """Возвращает выбранную строку таблицы в виде словаря {имя_колонки: значение}."""
        row_idx = self.table.currentRow()
        if row_idx < 0:
            return None
        row_data = {}
        for c_idx, col_name in enumerate(self.current_columns):
            item = self.table.item(row_idx, c_idx)
            row_data[col_name] = item.text() if item else ""
        return row_data

    def on_add_clicked(self):
        if self.current_table == "countries":
            dialog = CountryForm(self)
            if dialog.exec() == CountryForm.DialogCode.Accepted:
                self.refresh_current_table()
            return

        if self.current_table == "regions":
            dialog = RegionForm(self)
            if dialog.exec() == RegionForm.DialogCode.Accepted:
                self.refresh_current_table()
            return

        if self.current_table == "directions":
            dialog = DirectionForm(self)
            if dialog.exec() == DirectionForm.DialogCode.Accepted:
                self.refresh_current_table()
            return
        if self.current_table == "operators":
            dialog = OperatorForm(self)
            if dialog.exec() == OperatorForm.DialogCode.Accepted:
                self.refresh_current_table()
            return
        if self.current_table == "tour_types":
            dialog = TourTypeForm(self)
            if dialog.exec() == TourTypeForm.DialogCode.Accepted:
                self.refresh_current_table()
            return
        if self.current_table == "services":
            dialog = ServiceForm(self)
            if dialog.exec() == ServiceForm.DialogCode.Accepted:
                self.refresh_current_table()
            return

        if self.current_table == "persons":
            dialog = PersonForm(self)
            if dialog.exec() == PersonForm.DialogCode.Accepted:
                self.refresh_current_table()
            return
        if self.current_table == "tour_firms":
            dialog = TourFirmForm(self)
            if dialog.exec() == TourFirmForm.DialogCode.Accepted:
                self.refresh_current_table()
            return
        if self.current_table == "managers":
            dialog = ManagerForm(self)
            if dialog.exec() == ManagerForm.DialogCode.Accepted:
                self.refresh_current_table()
            return
        if self.current_table == "tours":
            dialog = TourForm(self)
            if dialog.exec() == TourForm.DialogCode.Accepted:
                self.refresh_current_table()
            return
        if self.current_table == "tour_clients":
            dialog = TourClientForm(self)
            if dialog.exec() == TourClientForm.DialogCode.Accepted:
                self.refresh_current_table()
            return

        if self.current_table == "tour_services":
            dialog = TourServiceForm(self)
            if dialog.exec() == TourServiceForm.DialogCode.Accepted:
                self.refresh_current_table()
            return

        QMessageBox.information(
            self, "Добавление", f"Форма добавления для '{self.current_table}' еще не реализована."
        )

    def on_edit_clicked(self):
        if not self.act_edit.isEnabled():
            return
        row = self._get_selected_row_dict()
        if not row:
            QMessageBox.warning(self, "Внимание", "Сначала выберите строку в таблице.")
            return

        if self.current_table == "countries":
            dialog = CountryForm(
                self,
                id_country=int(row["id_country"]),
                country_name=row["country_name"],
            )
            if dialog.exec() == CountryForm.DialogCode.Accepted:
                self.refresh_current_table()
            return

        if self.current_table == "regions":
            dialog = RegionForm(
                self,
                id_region=int(row["id_region"]),
                region_name=row["region_name"],
                country_name=row["country_name"],
            )
            if dialog.exec() == RegionForm.DialogCode.Accepted:
                self.refresh_current_table()
            return
        if self.current_table == "directions":
            dialog = DirectionForm(self, row_data=row)
            if dialog.exec() == DirectionForm.DialogCode.Accepted:
                self.refresh_current_table()
            return
        if self.current_table == "operators":
            dialog = OperatorForm(self, row_data=row)
            if dialog.exec() == OperatorForm.DialogCode.Accepted:
                self.refresh_current_table()
            return
        if self.current_table == "tour_types":
            dialog = TourTypeForm(self, row_data=row)
            if dialog.exec() == TourTypeForm.DialogCode.Accepted:
                self.refresh_current_table()
            return
        if self.current_table == "services":
            dialog = ServiceForm(self, row_data=row)
            if dialog.exec() == ServiceForm.DialogCode.Accepted:
                self.refresh_current_table()
            return
        if self.current_table == "persons":
            dialog = PersonForm(self, row_data=row)
            if dialog.exec() == PersonForm.DialogCode.Accepted:
                self.refresh_current_table()
            return
        if self.current_table == "tour_firms":
            dialog = TourFirmForm(self, row_data=row)
            if dialog.exec() == TourFirmForm.DialogCode.Accepted:
                self.refresh_current_table()
            return
        if self.current_table == "managers":
            dialog = ManagerForm(self, row_data=row)
            if dialog.exec() == ManagerForm.DialogCode.Accepted:
                self.refresh_current_table()
            return
        if self.current_table == "tours":
            dialog = TourForm(self, id_tour=int(row["id_tour"]))
            dialog.exec()
            self.refresh_current_table()
            return

    def on_delete_clicked(self):
        row = self._get_selected_row_dict()
        if not row:
            QMessageBox.warning(self, "Внимание", "Сначала выберите строку для удаления.")
            return

        if self.current_table == "countries":
            id_country = int(row["id_country"])
            country_name = row["country_name"]
            reply = QMessageBox.question(
                self,
                "Подтверждение удаления",
                f"Вы действительно хотите удалить страну «{country_name}» (ID: {id_country})?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                try:
                    delete_country(id_country)
                    self.refresh_current_table()
                except (ValueError, RuntimeError) as e:
                    QMessageBox.warning(self, "Ошибка удаления", str(e))
                except Exception as e:
                    QMessageBox.critical(self, "Непредвиденная ошибка", str(e))
            return

        if self.current_table == "regions":
            id_region = int(row["id_region"])
            region_name = row["region_name"]
            reply = QMessageBox.question(
                self,
                "Подтверждение удаления",
                f"Вы действительно хотите удалить регион «{region_name}» (ID: {id_region})?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                try:
                    delete_region(id_region)
                    self.refresh_current_table()
                except (ValueError, RuntimeError) as e:
                    QMessageBox.warning(self, "Ошибка удаления", str(e))
                except Exception as e:
                    QMessageBox.critical(self, "Непредвиденная ошибка", str(e))
            return
        if self.current_table == "directions":
            id_direction = int(row["id_direction"])
            direction_name = row["direction_name"]
            reply = QMessageBox.question(
                self,
                "Подтверждение удаления",
                f"Вы действительно хотите удалить направление «{direction_name}» (ID: {id_direction})?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                try:
                    delete_direction(id_direction)
                    self.refresh_current_table()
                except (ValueError, RuntimeError) as e:
                    QMessageBox.warning(self, "Ошибка удаления", str(e))
                except Exception as e:
                    QMessageBox.critical(self, "Непредвиденная ошибка", str(e))
            return
        if self.current_table == "operators":
            id_operator = int(row["id_operator"])
            operator_name = row["operator_name"]
            reply = QMessageBox.question(
                self,
                "Подтверждение удаления",
                f"Вы действительно хотите удалить туроператора «{operator_name}» (ID: {id_operator})?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                try:
                    delete_operator(id_operator)
                    self.refresh_current_table()
                except (ValueError, RuntimeError) as e:
                    QMessageBox.warning(self, "Ошибка удаления", str(e))
                except Exception as e:
                    QMessageBox.critical(self, "Непредвиденная ошибка", str(e))
            return
        if self.current_table == "tour_types":
            id_type = int(row["id_type"])
            type_name = row["type_name"]
            reply = QMessageBox.question(
                self,
                "Подтверждение удаления",
                f"Вы действительно хотите удалить тип тура «{type_name}» (ID: {id_type})?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                try:
                    delete_tour_type(id_type)
                    self.refresh_current_table()
                except (ValueError, RuntimeError) as e:
                    QMessageBox.warning(self, "Ошибка удаления", str(e))
                except Exception as e:
                    QMessageBox.critical(self, "Непредвиденная ошибка", str(e))
            return
        if self.current_table == "services":
            id_service = int(row["id_service"])
            service_name = row["service_name"]
            reply = QMessageBox.question(
                self,
                "Подтверждение удаления",
                f"Вы действительно хотите удалить услугу «{service_name}» (ID: {id_service})?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                try:
                    delete_service(id_service)
                    self.refresh_current_table()
                except (ValueError, RuntimeError) as e:
                    QMessageBox.warning(self, "Ошибка удаления", str(e))
                except Exception as e:
                    QMessageBox.critical(self, "Непредвиденная ошибка", str(e))
            return
        if self.current_table == "persons":
            id_person = int(row["id_person"])
            full_name = row["full_name"]
            reply = QMessageBox.question(
                self,
                "Подтверждение удаления",
                f"Вы действительно хотите удалить «{full_name}» (ID: {id_person})?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                try:
                    delete_person(id_person)
                    self.refresh_current_table()
                except (ValueError, RuntimeError) as e:
                    QMessageBox.warning(self, "Ошибка удаления", str(e))
                except Exception as e:
                    QMessageBox.critical(self, "Непредвиденная ошибка", str(e))
            return
        if self.current_table == "tour_firms":
            id_tour_firm = int(row["id_tour_firm"])
            firm_name = row["firm_name"]
            reply = QMessageBox.question(
                self,
                "Подтверждение удаления",
                f"Вы действительно хотите удалить турфирму «{firm_name}» (ID: {id_tour_firm})?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                try:
                    delete_tour_firm(id_tour_firm)
                    self.refresh_current_table()
                except (ValueError, RuntimeError) as e:
                    QMessageBox.warning(self, "Ошибка удаления", str(e))
                except Exception as e:
                    QMessageBox.critical(self, "Непредвиденная ошибка", str(e))
            return
        if self.current_table == "managers":
            id_manager = int(row["id_manager"])
            full_name = row["full_name"]
            reply = QMessageBox.question(
                self,
                "Подтверждение удаления",
                f"Вы действительно хотите удалить менеджера «{full_name}» (ID: {id_manager})?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                try:
                    delete_manager(id_manager)
                    self.refresh_current_table()
                except (ValueError, RuntimeError) as e:
                    QMessageBox.warning(self, "Ошибка удаления", str(e))
                except Exception as e:
                    QMessageBox.critical(self, "Непредвиденная ошибка", str(e))
            return
        if self.current_table == "tours":
            id_tour = int(row["id_tour"])
            tour_name = row["tour_name"]
            reply = QMessageBox.question(
                self,
                "Подтверждение удаления",
                f"Вы действительно хотите удалить тур «{tour_name}» (ID: {id_tour})?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                try:
                    delete_tour(id_tour)
                    self.refresh_current_table()
                except (ValueError, RuntimeError) as e:
                    QMessageBox.warning(self, "Ошибка удаления", str(e))
                except Exception as e:
                    QMessageBox.critical(self, "Непредвиденная ошибка", str(e))
            return
        if self.current_table == "tour_clients":
            id_tour = int(row["id_tour"])
            id_person = int(row["id_person"])
            reply = QMessageBox.question(
                self,
                "Подтверждение",
                f"Снять бронь клиента «{row.get('full_name', id_person)}» с тура «{row.get('tour_name', id_tour)}»?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                try:
                    remove_tour_client(id_tour, id_person)
                    self.refresh_current_table()
                except (ValueError, RuntimeError) as e:
                    QMessageBox.warning(self, "Ошибка удаления", str(e))
            return

        if self.current_table == "tour_services":
            id_tour = int(row["id_tour"])
            id_service = int(row["id_service"])
            reply = QMessageBox.question(
                self,
                "Подтверждение",
                f"Убрать услугу (ID: {id_service}) из тура (ID: {id_tour})?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                try:
                    remove_tour_service(id_tour, id_service)
                    self.refresh_current_table()
                except (ValueError, RuntimeError) as e:
                    QMessageBox.warning(self, "Ошибка удаления", str(e))
            return

        QMessageBox.information(
            self, "Удаление", f"Удаление записи из '{self.current_table}' еще не реализовано."
        )

    def on_reports_clicked(self):
        dialog = ReportsWindow(self)
        dialog.exec()

    def _create_tour_filters_panel(self) -> QGroupBox:
        box = QGroupBox("Фильтры туров")
        grid = QGridLayout(box)

        # Страна
        self.f_country = QComboBox()
        grid.addWidget(QLabel("Страна:"), 0, 0)
        grid.addWidget(self.f_country, 0, 1)

        # Тип отдыха
        self.f_type = QComboBox()
        grid.addWidget(QLabel("Тип отдыха:"), 0, 2)
        grid.addWidget(self.f_type, 0, 3)

        # Статус
        self.f_status = QComboBox()
        self.f_status.addItem("Все статусы", None)
        for st in ["Черновик", "Забронирован", "Оплачен", "Отменён", "Завершён"]:
            self.f_status.addItem(st, st)
        grid.addWidget(QLabel("Статус:"), 0, 4)
        grid.addWidget(self.f_status, 0, 5)

        # Месяц начала
        self.f_month = QComboBox()
        months = [
            "Все месяцы", "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
            "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"
        ]
        for idx, m_name in enumerate(months):
            self.f_month.addItem(m_name, None if idx == 0 else idx)
        grid.addWidget(QLabel("Месяц начала:"), 1, 0)
        grid.addWidget(self.f_month, 1, 1)

        # Услуга
        self.f_service = QComboBox()
        grid.addWidget(QLabel("Услуга:"), 1, 2)
        grid.addWidget(self.f_service, 1, 3)

        # Менеджер
        self.f_manager = QComboBox()
        grid.addWidget(QLabel("Менеджер:"), 1, 4)
        grid.addWidget(self.f_manager, 1, 5)

        # Цена от / до
        self.f_price_from = QDoubleSpinBox()
        self.f_price_from.setRange(0, 9999999)
        self.f_price_from.setDecimals(0)
        self.f_price_from.setSpecialValueText("Не важно")
        grid.addWidget(QLabel("Цена/сутки от:"), 2, 0)
        grid.addWidget(self.f_price_from, 2, 1)

        self.f_price_to = QDoubleSpinBox()
        self.f_price_to.setRange(0, 9999999)
        self.f_price_to.setDecimals(0)
        self.f_price_to.setSpecialValueText("Не важно")
        grid.addWidget(QLabel("Цена/сутки до:"), 2, 2)
        grid.addWidget(self.f_price_to, 2, 3)

        # Кнопки
        btn_apply = QPushButton("Применить фильтры")
        btn_apply.clicked.connect(self.refresh_current_table)
        grid.addWidget(btn_apply, 2, 4)

        btn_reset = QPushButton("Сбросить")
        btn_reset.clicked.connect(self.reset_tour_filters)
        grid.addWidget(btn_reset, 2, 5)

        self._reload_filter_combos()
        return box

    def _reload_filter_combos(self):
        """Заполняет выпадающие списки фильтров актуальными данными из БД."""

        def fill(combo: QComboBox, placeholder: str, items: list):
            current = combo.currentData()
            combo.clear()
            combo.addItem(placeholder, None)
            for item_id, label in items:
                combo.addItem(str(label), item_id)
            idx = combo.findData(current)
            if idx >= 0:
                combo.setCurrentIndex(idx)

        try:
            fill(self.f_country, "Все страны", get_countries_list())
            fill(self.f_type, "Все типы", get_tour_types_list())
            fill(self.f_service, "Все услуги", get_services_list())
            fill(self.f_manager, "Все менеджеры", get_managers_list())
        except Exception as e:
            QMessageBox.warning(self, "Ошибка фильтров", str(e))

    def reset_tour_filters(self):
        self.f_country.setCurrentIndex(0)
        self.f_type.setCurrentIndex(0)
        self.f_status.setCurrentIndex(0)
        self.f_month.setCurrentIndex(0)
        self.f_service.setCurrentIndex(0)
        self.f_manager.setCurrentIndex(0)
        self.f_price_from.setValue(0)
        self.f_price_to.setValue(0)
        self.search_input.clear()
        self.refresh_current_table()

    def apply_text_search(self, text: str):
        """Скрывает строки таблицы, не содержащие введённый текст."""
        query = text.strip().lower()
        visible_count = 0
        for row_idx in range(self.table.rowCount()):
            if not query:
                self.table.setRowHidden(row_idx, False)
                visible_count += 1
                continue
            match = False
            for col_idx in range(self.table.columnCount()):
                item = self.table.item(row_idx, col_idx)
                if item and query in item.text().lower():
                    match = True
                    break
            self.table.setRowHidden(row_idx, not match)
            if match:
                visible_count += 1