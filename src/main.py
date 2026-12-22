"""Консольный интерфейс проекта."""
import os
from pathlib import Path
from pprint import pprint

from dotenv import load_dotenv
import psycopg2

from .api import AircraftAPI, APIError, OpenSkyAircraftAPI
from .db import DBManager

COUNTRIES = (
    "Switzerland", "Austria", "Portugal", "Ireland", "Belgium",
    "Netherlands", "Denmark", "Czechia", "Slovakia", "Hungary",
)


def refresh(api: AircraftAPI, database: DBManager) -> None:
    """Получить данные десяти стран и записать их одной транзакцией."""
    snapshot = {}
    for country in COUNTRIES:
        bounds = api.country_bounds(country)
        planes = [plane for plane in api.get_aircraft(country) if not plane.on_ground]
        snapshot[country] = bounds, planes
        print(f"{country}: {len(planes)} воздушных судов")
    database.replace_snapshot(snapshot)


def interact(api: AircraftAPI, database: DBManager) -> None:
    """Предоставить пользователю загрузку и пять методов DBManager."""
    actions = {
        "2": database.get_countries_and_aeroplanes_count,
        "3": database.get_all_aeroplanes,
        "4": database.get_avg_speed,
        "5": database.get_aeroplanes_with_higher_speed,
    }
    while True:
        try:
            choice = input(
                "\n1 Загрузка | 2 Страны и количество | 3 Все самолёты | "
                "4 Средняя скорость | 5 Выше средней | 6 Поиск позывного | 0 Выход: "
            ).strip()
            if choice == "0":
                return
            if choice == "1":
                refresh(api, database)
            elif choice in actions:
                pprint(actions[choice]())
            elif choice == "6":
                keyword = input("Часть позывного: ").strip()
                if keyword:
                    pprint(database.get_aeroplanes_with_keyword(keyword))
            else:
                print("Выберите пункт меню.")
        except (EOFError, KeyboardInterrupt):
            return
        except (APIError, ValueError, psycopg2.Error) as exc:
            print(f"Ошибка: {exc}")


def main() -> None:
    """Прочитать настройки, подготовить БД и открыть меню."""
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    config = {
        "host": os.getenv("DB_HOST", "localhost"),
        "port": os.getenv("DB_PORT", "5432"),
        "dbname": os.getenv("DB_NAME", "aircraft_database"),
        "user": os.getenv("DB_USER", "postgres"),
        "password": os.getenv("DB_PASSWORD", ""),
        "connect_timeout": 5,
    }
    db = DBManager(config)
    try:
        db.initialize()
        api = OpenSkyAircraftAPI(
            os.getenv("OPENSKY_CLIENT_ID", ""),
            os.getenv("OPENSKY_CLIENT_SECRET", ""),
            os.getenv("NOMINATIM_USER_AGENT", "skypro-aircraft-database/1.0"),
        )
        interact(api, db)
    except (ValueError, psycopg2.Error) as exc:
        raise SystemExit(f"Ошибка настройки: {exc}") from exc


if __name__ == "__main__":
    main()
