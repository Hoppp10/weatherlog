"""Тесты модели и валидации."""
import pytest

from desktop.exceptions import ValidationError
from desktop.models import WeatherRecord


def test_valid_record_passes():
    WeatherRecord("Москва", 12.5, 60, "облачно").validate()


@pytest.mark.parametrize("city", ["", "   "])
def test_empty_city_rejected(city):
    with pytest.raises(ValidationError):
        WeatherRecord(city, 10, 50).validate()


def test_city_too_long():
    with pytest.raises(ValidationError):
        WeatherRecord("A" * 121, 10, 50).validate()


@pytest.mark.parametrize("temp", [-100, 61, 999])
def test_temperature_out_of_range(temp):
    with pytest.raises(ValidationError):
        WeatherRecord("Сочи", temp, 50).validate()


@pytest.mark.parametrize("hum", [-1, 101])
def test_humidity_out_of_range(hum):
    with pytest.raises(ValidationError):
        WeatherRecord("Сочи", 20, hum).validate()


def test_description_too_long():
    with pytest.raises(ValidationError):
        WeatherRecord("Сочи", 20, 50, "x" * 256).validate()