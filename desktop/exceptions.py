"""Собственные исключения приложения WeatherLog."""

class WeatherAppError(Exception):
    """Базовое исключение приложения."""

class ValidationError(WeatherAppError):
    """Ошибка валидации входных данных."""

    def __init__(self, field: str, message: str) -> None:
        self.field = field
        self.message = message
        super().__init__(f"{field}: {message}")

class RepositoryError(WeatherAppError):
    """Ошибка уровня доступа к данным (БД)."""

class RecordNotFoundError(RepositoryError):
    """Запись не найдена."""

    def __init__(self, record_id: int) -> None:
        self.record_id = record_id
        super().__init__(f"Запись с id={record_id} не найдена")
