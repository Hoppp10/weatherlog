-- Инициализация схемы при первом запуске контейнера
CREATE TABLE IF NOT EXISTS weather_records (
    id          SERIAL PRIMARY KEY,
    city        VARCHAR(120)  NOT NULL,
    temperature DOUBLE PRECISION NOT NULL,
    humidity    INTEGER       NOT NULL,
    description VARCHAR(255)  NOT NULL DEFAULT '',
    created_at  TIMESTAMP     NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_weather_city ON weather_records (city);
CREATE INDEX IF NOT EXISTS idx_weather_created ON weather_records (created_at);
