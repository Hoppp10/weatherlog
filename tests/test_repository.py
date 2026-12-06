"""Тесты репозитория (SQLite in-memory)."""
import pytest

from desktop.exceptions import RecordNotFoundError
from desktop.models import WeatherRecord


def test_add_and_list(service):
    service.add_record("Москва", 10.0, 55, "ясно")
    service.add_record("Казань", 5.5, 70, "снег")
    records = service.list_records()
    assert len(records) == 2
    cities = {r.city for r in records}
    assert cities == {"Москва", "Казань"}


def test_add_assigns_id_and_time(service):
    rec = service.add_record("Сочи", 25.0, 80, "солнечно")
    assert rec.id is not None
    assert rec.created_at is not None


def test_delete(service):
    rec = service.add_record("Питер", 8.0, 75, "дождь")
    service.delete_record(rec.id)
    assert service.list_records() == []


def test_delete_missing_raises(service):
    with pytest.raises(RecordNotFoundError):
        service.delete_record(9999)


def test_update(service):
    rec = service.add_record("Пермь", 3.0, 50, "пасмурно")
    rec.temperature = 7.5
    rec.description = "прояснилось"
    service.update_record(rec)
    stored = service.repo.get(rec.id)
    assert stored.temperature == 7.5
    assert stored.description == "прояснилось"


def test_activity_by_day(service):
    service.add_record("A", 1.0, 10)
    service.add_record("B", 2.0, 20)
    activity = service.activity_by_day()
    assert len(activity) == 1
    assert activity[0][1] == 2