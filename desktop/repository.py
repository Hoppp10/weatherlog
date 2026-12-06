"""Слой доступа к данным. Абстракция над PostgreSQL и SQLite (для тестов)."""
from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Iterator

from .exceptions import RecordNotFoundError, RepositoryError
from .models import WeatherRecord

try:  # psycopg нужен только для PostgreSQL
    import psycopg
except ImportError:  # pragma: no cover - при тестах на sqlite
    psycopg = None  # type: ignore

import sqlite3

_SCHEMA = """
CREATE TABLE IF NOT EXISTS weather_records (
    id          SERIAL PRIMARY KEY,
    city        VARCHAR(120)  NOT NULL,
    temperature DOUBLE PRECISION NOT NULL,
    humidity    INTEGER       NOT NULL,
    description VARCHAR(255)  NOT NULL DEFAULT '',
    created_at  TIMESTAMP     NOT NULL DEFAULT NOW()
);
"""

_SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS weather_records (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    city        TEXT    NOT NULL,
    temperature REAL    NOT NULL,
    humidity    INTEGER NOT NULL,
    description TEXT    NOT NULL DEFAULT '',
    created_at  TEXT    NOT NULL
);
"""

class WeatherRepository:
    """Репозиторий записей о погоде.

    Поддерживает два бэкенда:
    * ``postgres`` — рабочая БД в Docker;
    * ``sqlite``   — для быстрых тестов без Docker.
    """

    def __init__(self, backend: str = "postgres", dsn: str | None = None) -> None:
        self.backend = backend
        self.dsn = dsn or self._build_dsn()
        self._init_schema()

    # ------------------------------------------------------------------ utils
    @staticmethod
    def _build_dsn() -> str:
        host = os.getenv("DB_HOST", "localhost")
        port = os.getenv("DB_PORT", "5433")
        name = os.getenv("DB_NAME", "weatherdb")
        user = os.getenv("DB_USER", "weather")
        pwd = os.getenv("DB_PASSWORD", "weather")
        return f"host={host} port={port} dbname={name} user={user} password={pwd}"

    @contextmanager
    def _connect(self) -> Iterator[object]:
        try:
            if self.backend == "postgres":
                if psycopg is None:
                    raise RepositoryError("psycopg не установлен")
                conn = psycopg.connect(self.dsn, autocommit=True)
            else:
                conn = sqlite3.connect(self.dsn, check_same_thread=False)
                conn.row_factory = sqlite3.Row
            yield conn
        except RepositoryError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise RepositoryError(f"Ошибка БД: {exc}") from exc
        finally:
            try:
                conn.close()  # type: ignore[union-attr]
            except Exception:  # noqa: BLE001
                pass

    def _init_schema(self) -> None:
        schema = _SCHEMA if self.backend == "postgres" else _SQLITE_SCHEMA
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(schema)
            conn.commit()

    # ------------------------------------------------------------------- CRUD
    def add(self, record: WeatherRecord) -> WeatherRecord:
        record.validate()
        with self._connect() as conn:
            cur = conn.cursor()
            if self.backend == "postgres":
                cur.execute(
                    """INSERT INTO weather_records (city, temperature, humidity, description)
                       VALUES (%s, %s, %s, %s) RETURNING id, created_at""",
                    (record.city.strip(), record.temperature, record.humidity,
                     record.description.strip()),
                )
                row = cur.fetchone()
                record.id = row[0]
                record.created_at = row[1]
            else:
                cur.execute(
                    """INSERT INTO weather_records (city, temperature, humidity, description, created_at)
                       VALUES (?, ?, ?, ?, ?)""",
                    (record.city.strip(), record.temperature, record.humidity,
                     record.description.strip(), record.created_at.isoformat()),
                )
                record.id = cur.lastrowid
            conn.commit()
        return record

    def all(self) -> list[WeatherRecord]:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT id, city, temperature, humidity, description, created_at "
                "FROM weather_records ORDER BY created_at DESC, id DESC"
            )
            rows = cur.fetchall()
        return [WeatherRecord.from_row(tuple(r)) for r in rows]

    def delete(self, record_id: int) -> None:
        with self._connect() as conn:
            cur = conn.cursor()
            if self.backend == "postgres":
                cur.execute("DELETE FROM weather_records WHERE id = %s", (record_id,))
            else:
                cur.execute("DELETE FROM weather_records WHERE id = ?", (record_id,))
            if cur.rowcount == 0:
                raise RecordNotFoundError(record_id)
            conn.commit()

    def get(self, record_id: int) -> WeatherRecord:
        with self._connect() as conn:
            cur = conn.cursor()
            if self.backend == "postgres":
                cur.execute(
                    "SELECT id, city, temperature, humidity, description, created_at "
                    "FROM weather_records WHERE id = %s",
                    (record_id,),
                )
            else:
                cur.execute(
                    "SELECT id, city, temperature, humidity, description, created_at "
                    "FROM weather_records WHERE id = ?",
                    (record_id,),
                )
            row = cur.fetchone()
        if row is None:
            raise RecordNotFoundError(record_id)
        return WeatherRecord.from_row(tuple(row))

    def update(self, record: WeatherRecord) -> WeatherRecord:
        record.validate()
        if record.id is None:
            raise RepositoryError("Нельзя обновить запись без id")
        with self._connect() as conn:
            cur = conn.cursor()
            if self.backend == "postgres":
                cur.execute(
                    """UPDATE weather_records
                       SET city=%s, temperature=%s, humidity=%s, description=%s
                       WHERE id=%s""",
                    (record.city.strip(), record.temperature, record.humidity,
                     record.description.strip(), record.id),
                )
            else:
                cur.execute(
                    """UPDATE weather_records
                       SET city=?, temperature=?, humidity=?, description=?
                       WHERE id=?""",
                    (record.city.strip(), record.temperature, record.humidity,
                     record.description.strip(), record.id),
                )
            if cur.rowcount == 0:
                raise RecordNotFoundError(record.id)
            conn.commit()
        return record
