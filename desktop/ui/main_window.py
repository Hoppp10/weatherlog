"""Главное окно PySide6."""
from __future__ import annotations

from PySide6.QtCharts import QChart, QChartView, QBarSeries, QBarSet, QBarCategoryAxis, QValueAxis
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QPainter
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QDoubleSpinBox, QSpinBox, QPushButton, QTableWidget,
    QTableWidgetItem, QLabel, QPlainTextEdit, QMessageBox, QHeaderView,
)

from ..exceptions import ValidationError, WeatherAppError
from ..service import WeatherService

class MainWindow(QMainWindow):
    def __init__(self, service: WeatherService) -> None:
        super().__init__()
        self.service = service
        self.setWindowTitle("WeatherLog — учёт погоды")
        self.resize(1000, 720)
        self._build_menu()
        self._build_ui()
        self.refresh_table()
        self.refresh_chart()

    # ------------------------------------------------------------------ menu
    def _build_menu(self) -> None:
        menu = self.menuBar().addMenu("Файл")
        exit_action = QAction("Выход", self)
        exit_action.triggered.connect(self.close)
        menu.addAction(exit_action)

        help_menu = self.menuBar().addMenu("Справка")
        about = QAction("О программе", self)
        about.triggered.connect(
            lambda: QMessageBox.information(
                self, "О программе",
                "WeatherLog — лабораторная работа №3, вариант 5.\n"
                "PySide6 + PostgreSQL + FastAPI.",
            )
        )
        help_menu.addAction(about)

    # -------------------------------------------------------------------- ui
    def _build_ui(self) -> None:
        central = QWidget()
        root = QVBoxLayout(central)

        # --- form ---
        form_box = QFormLayout()
        self.city_input = QLineEdit()
        self.temp_input = QDoubleSpinBox()
        self.temp_input.setRange(-90, 60)
        self.hum_input = QSpinBox()
        self.hum_input.setRange(0, 100)
        self.desc_input = QLineEdit()
        form_box.addRow(QLabel("Город:"), self.city_input)
        form_box.addRow(QLabel("Температура (°C):"), self.temp_input)
        form_box.addRow(QLabel("Влажность (%):"), self.hum_input)
        form_box.addRow(QLabel("Описание:"), self.desc_input)
        root.addLayout(form_box)

        # --- buttons ---
        btns = QHBoxLayout()
        self.add_btn = QPushButton("Добавить")
        self.add_btn.clicked.connect(self.on_add)
        self.delete_btn = QPushButton("Удалить выбранное")
        self.delete_btn.clicked.connect(self.on_delete)
        self.refresh_btn = QPushButton("Обновить")
        self.refresh_btn.clicked.connect(self.on_refresh)
        btns.addWidget(self.add_btn)
        btns.addWidget(self.delete_btn)
        btns.addWidget(self.refresh_btn)
        root.addLayout(btns)

        # --- table ---
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["ID", "Город", "Темп., °C", "Влажность, %", "Описание", "Создано"]
        )
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        root.addWidget(self.table)

        # --- chart ---
        self.chart_view = QChartView()
        self.chart_view.setRenderHint(QPainter.Antialiasing)
        self.chart_view.setMinimumHeight(180)
        root.addWidget(self.chart_view)

        # --- log ---
        root.addWidget(QLabel("Лог активности:"))
        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumHeight(120)
        root.addWidget(self.log_view)

        self.setCentralWidget(central)

    # --------------------------------------------------------------- helpers
    def log(self, message: str) -> None:
        from datetime import datetime
        self.log_view.appendPlainText(f"[{datetime.now():%H:%M:%S}] {message}")

    def _load_table(self) -> None:
        records = self.service.list_records()
        self.table.setRowCount(0)
        for r in records:
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(str(r.id)))
            self.table.setItem(row, 1, QTableWidgetItem(r.city))
            self.table.setItem(row, 2, QTableWidgetItem(f"{r.temperature:.1f}"))
            self.table.setItem(row, 3, QTableWidgetItem(str(r.humidity)))
            self.table.setItem(row, 4, QTableWidgetItem(r.description))
            self.table.setItem(row, 5, QTableWidgetItem(str(r.created_at)[:19]))

    def refresh_table(self) -> None:
        try:
            self._load_table()
        except WeatherAppError as exc:
            self.log(f"Ошибка загрузки: {exc}")
            QMessageBox.critical(self, "Ошибка", str(exc))

    def refresh_chart(self) -> None:
        try:
            data = self.service.activity_by_day()
        except WeatherAppError as exc:
            self.log(f"Ошибка графика: {exc}")
            return
        chart = QChart()
        chart.setTitle("Активность по дням")
        series = QBarSeries()
        bar_set = QBarSet("Записей")
        categories = []
        for day, count in data:
            bar_set.append(count)
            categories.append(day)
        series.append(bar_set)
        chart.addSeries(series)
        axis_x = QBarCategoryAxis()
        axis_x.append(categories or ["—"])
        chart.addAxis(axis_x, Qt.AlignBottom)
        series.attachAxis(axis_x)
        axis_y = QValueAxis()
        axis_y.setLabelFormat("%d")
        chart.addAxis(axis_y, Qt.AlignLeft)
        series.attachAxis(axis_y)
        self.chart_view.setChart(chart)

    # --------------------------------------------------------------- actions
    def on_add(self) -> None:
        try:
            self.service.add_record(
                city=self.city_input.text(),
                temperature=self.temp_input.value(),
                humidity=self.hum_input.value(),
                description=self.desc_input.text(),
            )
        except ValidationError as exc:
            self.log(f"Валидация: {exc}")
            QMessageBox.warning(self, "Некорректные данные", str(exc))
            return
        except WeatherAppError as exc:
            self.log(f"Ошибка добавления: {exc}")
            QMessageBox.critical(self, "Ошибка", str(exc))
            return
        self.log(f"Добавлено: {self.city_input.text()} "
                 f"{self.temp_input.value()}°C")
        self.city_input.clear()
        self.desc_input.clear()
        self.refresh_table()
        self.refresh_chart()

    def on_delete(self) -> None:
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.information(self, "Удаление", "Выберите запись в таблице")
            return
        rec_id = int(self.table.item(row, 0).text())
        try:
            self.service.delete_record(rec_id)
        except WeatherAppError as exc:
            self.log(f"Ошибка удаления: {exc}")
            QMessageBox.critical(self, "Ошибка", str(exc))
            return
        self.log(f"Удалена запись id={rec_id}")
        self.refresh_table()
        self.refresh_chart()

    def on_refresh(self) -> None:
        self.refresh_table()
        self.refresh_chart()
        self.log("Данные обновлены")
