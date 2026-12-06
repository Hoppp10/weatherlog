"""Веб-версия WeatherLog на FastAPI: HTML CRUD + JSON API (без Jinja2)."""
from __future__ import annotations

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from desktop.exceptions import RecordNotFoundError, ValidationError
from desktop.repository import WeatherRepository
from desktop.service import WeatherService

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
service: WeatherService | None = None

@asynccontextmanager
async def lifespan(_: FastAPI):
    global service
    repo = WeatherRepository(backend="postgres")
    service = WeatherService(repo)
    yield

app = FastAPI(title="WeatherLog API", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")

def _svc() -> WeatherService:
    if service is None:
        raise HTTPException(503, "Сервис не инициализирован")
    return service

# ------------------------------------------------------------------ HTML CRUD
@app.get("/", response_class=HTMLResponse)
def index():
    records = _svc().list_records()
    chart = _svc().activity_by_day()
    
    rows = ""
    for r in records:
        rows += f"""
        <tr>
            <td>{r.id}</td>
            <td>{r.city}</td>
            <td>{r.temperature:.1f} °C</td>
            <td>{r.humidity} %</td>
            <td>{r.description}</td>
            <td>{str(r.created_at)[:19]}</td>
            <td class="actions">
                <a class="btn" href="/edit/{r.id}">✏️</a>
                <form action="/delete/{r.id}" method="post" onsubmit="return confirm('Удалить запись?')">
                    <button class="btn danger" type="submit">🗑</button>
                </form>
            </td>
        </tr>
        """
    
    if not rows:
        rows = '<tr><td colspan="7" class="empty">Записей пока нет. Добавьте первую!</td></tr>'

    chart_html = ""
    for day, count in chart:
        width = count * 20
        chart_html += f"""
        <li style="margin-bottom: 8px;">
            <strong>{day}:</strong> 
            <span style="display: inline-block; height: 16px; background-color: #4d6bfe; width: {width}px; min-width: 20px; border-radius: 4px;"></span>
            {count} записей
        </li>
        """
    if not chart_html:
        chart_html = '<li class="empty">Нет данных для графика</li>'

    html = f"""
    <!DOCTYPE html>
    <html lang="ru">
    <head>
      <meta charset="UTF-8" />
      <title>WeatherLog — записи</title>
      <link rel="stylesheet" href="/static/style.css" />
    </head>
    <body>
      <header>
        <h1>🌤 WeatherLog</h1>
        <p class="sub">Лабораторная работа №3 — вариант 5 (погодное приложение)</p>
      </header>
      <main>
        <section class="card">
          <h2>Добавить запись</h2>
          <form action="/add" method="post" class="grid">
            <label>Город <input name="city" required maxlength="120" /></label>
            <label>Температура (°C) <input name="temperature" type="number" step="0.1" min="-90" max="60" required /></label>
            <label>Влажность (%) <input name="humidity" type="number" min="0" max="100" required /></label>
            <label>Описание <input name="description" maxlength="255" /></label>
            <button type="submit">Добавить</button>
          </form>
        </section>

        <section class="card">
          <h2>Записи ({len(records)})</h2>
          <table>
            <thead>
              <tr><th>ID</th><th>Город</th><th>Темп.</th><th>Влаж.</th><th>Описание</th><th>Создано</th><th></th></tr>
            </thead>
            <tbody>
              {rows}
            </tbody>
          </table>
        </section>

        <section class="card">
          <h2>Активность по дням</h2>
          <ul style="list-style-type: none; padding: 0;">
            {chart_html}
          </ul>
        </section>
      </main>
      <footer>PySide6 · FastAPI · PostgreSQL · pytest</footer>
    </body>
    </html>
    """
    return HTMLResponse(html)


@app.post("/add")
def add_form(city: str = Form(...), temperature: float = Form(...), humidity: int = Form(...), description: str = Form("")):
    try:
        _svc().add_record(city, temperature, humidity, description)
    except ValidationError as exc:
        raise HTTPException(400, str(exc))
    return RedirectResponse("/", status_code=303)


@app.post("/delete/{record_id}")
def delete_form(record_id: int):
    try:
        _svc().delete_record(record_id)
    except RecordNotFoundError as exc:
        raise HTTPException(404, str(exc))
    return RedirectResponse("/", status_code=303)


@app.get("/edit/{record_id}", response_class=HTMLResponse)
def edit_page(record_id: int):
    try:
        record = _svc().repo.get(record_id)
    except RecordNotFoundError as exc:
        raise HTTPException(404, str(exc))
    
    html = f"""
    <!DOCTYPE html>
    <html lang="ru">
    <head>
      <meta charset="UTF-8" />
      <title>Редактирование — WeatherLog</title>
      <link rel="stylesheet" href="/static/style.css" />
    </head>
    <body>
      <header><h1>🌤 WeatherLog</h1></header>
      <main>
        <section class="card">
          <h2>Редактировать запись #{record.id}</h2>
          <form action="/edit/{record.id}" method="post" class="grid">
            <label>Город <input name="city" value="{record.city}" required maxlength="120" /></label>
            <label>Температура (°C) <input name="temperature" type="number" step="0.1" min="-90" max="60" value="{record.temperature}" required /></label>
            <label>Влажность (%) <input name="humidity" type="number" min="0" max="100" value="{record.humidity}" required /></label>
            <label>Описание <input name="description" value="{record.description}" maxlength="255" /></label>
            <button type="submit">Сохранить</button>
          </form>
          <p style="margin-top: 16px;"><a href="/">← Назад к списку</a></p>
        </section>
      </main>
    </body>
    </html>
    """
    return HTMLResponse(html)


@app.post("/edit/{record_id}")
def edit_form(record_id: int, city: str = Form(...), temperature: float = Form(...), humidity: int = Form(...), description: str = Form("")):
    try:
        rec = _svc().repo.get(record_id)
        rec.city = city
        rec.temperature = temperature
        rec.humidity = humidity
        rec.description = description
        _svc().update_record(rec)
    except ValidationError as exc:
        raise HTTPException(400, str(exc))
    except RecordNotFoundError as exc:
        raise HTTPException(404, str(exc))
    return RedirectResponse("/", status_code=303)

# ------------------------------------------------------------------- JSON API
@app.get("/api/records")
def api_list():
    return [{"id": r.id, "city": r.city, "temperature": r.temperature, "humidity": r.humidity, "description": r.description, "created_at": str(r.created_at)} for r in _svc().list_records()]

@app.post("/api/records", status_code=201)
def api_create(city: str = Form(...), temperature: float = Form(...), humidity: int = Form(...), description: str = Form("")):
    try:
        rec = _svc().add_record(city, temperature, humidity, description)
    except ValidationError as exc:
        raise HTTPException(400, str(exc))
    return {"id": rec.id}

@app.delete("/api/records/{record_id}", status_code=204)
def api_delete(record_id: int):
    try:
        _svc().delete_record(record_id)
    except RecordNotFoundError as exc:
        raise HTTPException(404, str(exc))

@app.get("/api/activity")
def api_activity():
    return [{"date": d, "count": c} for d, c in _svc().activity_by_day()]