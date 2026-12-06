"""Сервисный слой — бизнес-логика поверх репозитория."""
from __future__ import annotations

from collections import Counter
from datetime import datetime

from .models import WeatherRecord
from .repository import WeatherRepository

class WeatherService:
    def __init__(self, repo: WeatherRepository) -> None:
        self.repo = repo

    def add_record(self, city: str, temperature: float, humidity: int,
                   description: str = "") -> WeatherRecord:
        record = WeatherRecord(
            city=city, temperature=temperature,
            humidity=humidity, description=description,
        )
        return self.repo.add(record)

    def list_records(self) -> list[WeatherRecord]:
        return self.repo.all()

    def delete_record(self, record_id: int) -> None:
        self.repo.delete(record_id)

    def update_record(self, record: WeatherRecord) -> WeatherRecord:
        return self.repo.update(record)

    def activity_by_day(self) -> list[tuple[str, int]]:
        """Возвращает количество записей по датам (для графика)."""
        dates = [r.created_at.date().isoformat() if isinstance(r.created_at, datetime)
                 else str(r.created_at)[:10] for r in self.repo.all()]
        counter = Counter(dates)
        return sorted(counter.items())
