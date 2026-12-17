from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget,
    QTableWidget, QTableWidgetItem, QHeaderView, QDateEdit,
    QPushButton, QLabel, QMessageBox
)
from PyQt6.QtCore import QDate
from database.queries import (
    get_manager_sales_report,
    get_directions_sales_report,
    get_operators_sales_report,
)

REPORT_COLUMN_LABELS = {
    "manager_name": "Менеджер",
    "full_name": "Менеджер",
    "firm_name": "Турфирма",
    "tours_count": "Кол-во туров",
    "total_tours": "Кол-во туров",
    "total_sales": "Сумма продаж",
    "total_revenue": "Выручка",
    "direction_name": "Направление / Отель",
    "country_name": "Страна",
    "region_name": "Регион",
    "clients_count": "Кол-во клиентов",
    "operator_name": "Туроператор",
    "total_sales_sum": "Сумма продаж",
}


class ReportsWindow(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Аналитические отчёты")
        self.resize(820, 520)

        layout = QVBoxLayout(self)

        # Панель выбора периода
        period_bar = QHBoxLayout()
        period_bar.addWidget(QLabel("Период с:"))

        self.date_from = QDateEdit()
        self.date_from.setCalendarPopup(True)
        self.date_from.setDisplayFormat("yyyy-MM-dd")
        self.date_from.setDate(QDate(QDate.currentDate().year(), 1, 1))
        period_bar.addWidget(self.date_from)

        period_bar.addWidget(QLabel("по:"))

        self.date_to = QDateEdit()
        self.date_to.setCalendarPopup(True)
        self.date_to.setDisplayFormat("yyyy-MM-dd")
        self.date_to.setDate(QDate(QDate.currentDate().year(), 12, 31))
        period_bar.addWidget(self.date_to)

        btn_build = QPushButton("Сформировать отчёты")
        btn_build.clicked.connect(self.load_all_reports)
        period_bar.addWidget(btn_build)
        period_bar.addStretch()

        layout.addLayout(period_bar)

        # Вкладки отчётов
        self.tabs = QTabWidget()
        self.table_managers = self._create_table()
        self.table_directions = self._create_table()
        self.table_operators = self._create_table()

        self.tabs.addTab(self._wrap_table(self.table_managers), "Продажи по менеджерам")
        self.tabs.addTab(self._wrap_table(self.table_directions), "Продажи по направлениям")
        self.tabs.addTab(self._wrap_table(self.table_operators), "Продажи по туроператорам")

        layout.addWidget(self.tabs)

        # Кнопка закрытия
        bottom_bar = QHBoxLayout()
        bottom_bar.addStretch()
        btn_close = QPushButton("Закрыть")
        btn_close.clicked.connect(self.accept)
        bottom_bar.addWidget(btn_close)
        layout.addLayout(bottom_bar)

        self.load_all_reports()

    def _create_table(self) -> QTableWidget:
        table = QTableWidget()
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        return table

    def _wrap_table(self, table: QTableWidget) -> QWidget:
        container = QWidget()
        vbox = QVBoxLayout(container)
        vbox.addWidget(table)
        return container

    def _fill_table(self, table: QTableWidget, columns: list, rows: list):
        table.clear()
        table.setColumnCount(len(columns))
        table.setRowCount(len(rows))

        headers = [REPORT_COLUMN_LABELS.get(col, col) for col in columns]
        table.setHorizontalHeaderLabels(headers)

        for r_idx, row in enumerate(rows):
            for c_idx, val in enumerate(row):
                text = "" if val is None else str(val)
                table.setItem(r_idx, c_idx, QTableWidgetItem(text))

    def load_all_reports(self):
        d_from = self.date_from.date().toPyDate()
        d_to = self.date_to.date().toPyDate()

        if d_from > d_to:
            QMessageBox.warning(
                self, "Ошибка периода", "Дата начала периода не может быть позже даты окончания."
            )
            return

        try:
            cols, rows = get_manager_sales_report(d_from, d_to)
            self._fill_table(self.table_managers, cols, rows)

            cols, rows = get_directions_sales_report(d_from, d_to)
            self._fill_table(self.table_directions, cols, rows)

            cols, rows = get_operators_sales_report(d_from, d_to)
            self._fill_table(self.table_operators, cols, rows)
        except (ValueError, RuntimeError) as e:
            QMessageBox.warning(self, "Ошибка формирования отчёта", str(e))
        except Exception as e:
            QMessageBox.critical(self, "Непредвиденная ошибка", str(e))