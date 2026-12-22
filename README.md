# Поиск информации с подключением БД

Проект №3 Skypro. Программа запрашивает координаты десяти стран через Nominatim (© OpenStreetMap contributors), загружает воздушные суда из OpenSky и хранит их в PostgreSQL.

## Запуск

В PowerShell из корня проекта:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Создайте отдельную базу `aircraft_database` через pgAdmin либо SQL-команду `CREATE DATABASE aircraft_database;`. Заполните данные подключения в `.env`. При первом запуске таблицы создаются автоматически.

```powershell
.\.venv\Scripts\python.exe -m src.main
```

Пункт 1 обновляет данные по десяти странам. Пункты 2–6 выполняют пять запросов DBManager. Скорость измеряется в м/с, высота в метрах. Страны хранения обозначают прямоугольники, поэтому пограничный самолёт может относиться к двум странам. При вычислении средней скорости он учитывается один раз. Суда на земле исключаются. Если API-запрос завершится ошибкой, предыдущие сведения сохраняются.

Для расширенного лимита API используйте OpenSky OAuth2 через переменные OPENSKY_CLIENT_ID и OPENSKY_CLIENT_SECRET. Без них используются анонимные запросы. Секреты остаются в локальном .env.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```
