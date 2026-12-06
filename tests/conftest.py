"""Фикстуры тестов: репозиторий на временном файле SQLite."""
import sys
import tempfile
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from desktop.repository import WeatherRepository
from desktop.service import WeatherService


@pytest.fixture()
def service():
    # Создаем временный файл для БД
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    
    repo = WeatherRepository(backend="sqlite", dsn=path)
    yield WeatherService(repo)
    
    # Удаляем файл после теста
    os.remove(path)


@pytest.fixture()
def repo():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    
    r = WeatherRepository(backend="sqlite", dsn=path)
    yield r
    
    os.remove(path)