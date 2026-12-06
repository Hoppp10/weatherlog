"""Точка входа десктопного приложения."""
from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication, QMessageBox

from .repository import WeatherRepository
from .service import WeatherService
from .ui.main_window import MainWindow

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def main() -> int:
    app = QApplication(sys.argv)
    try:
        repo = WeatherRepository(backend="postgres")
        service = WeatherService(repo)
    except Exception as exc:  # noqa: BLE001
        QMessageBox.critical(
            None, "Ошибка подключения к БД",
            f"Не удалось подключиться к PostgreSQL.\n\n{exc}\n\n"
            "Убедитесь, что запущен контейнер: docker compose up -d db",
        )
        return 1
    window = MainWindow(service)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())