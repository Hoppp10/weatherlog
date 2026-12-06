"""Доменные модели и валидация."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from .exceptions import ValidationError

@dataclass
class WeatherRecord:
    """Запись наблюдения за погодой."""

    city: str
    temperature: float
    humidity: int
    description: str = ""
    id: int | None = None
    created_at: datetime = field(default_factory=datetime.now)

    def validate(self) -> None:
        """Проверяет корректность полей, иначе бросает ValidationError."""
        if not self.city or not self.city.strip():
            raise ValidationError("city", "Город не может быть пустым")
        if len(self.city) > 120:
            raise ValidationError("city", "Название города слишком длинное (макс. 120)")
        if not (-90.0 <= self.temperature <= 60.0):
            raise ValidationError("temperature", "Температура должна быть в диапазоне -90..60 °C")
        if not (0 <= self.humidity <= 100):
            raise ValidationError("humidity", "Влажность должна быть в диапазоне 0..100 %")
        if len(self.description) > 255:
            raise ValidationError("description", "Описание слишком длинное (макс. 255)")

    @classmethod
    def from_row(cls, row: tuple) -> "WeatherRecord":
        """Создаёт запись из строки результата SQL-запроса."""
        rec_id, city, temp, hum, desc, created = row
        return cls(
            id=rec_id,
            city=city,
            temperature=float(temp),
            humidity=int(hum),
            description=desc or "",
            created_at=created,
        )
