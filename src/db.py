"""Схема PostgreSQL, загрузка данных и запросы."""
from contextlib import closing
from collections.abc import Mapping

import psycopg2
from psycopg2.extras import execute_values

from .models import Aircraft


class DBManager:
    """Работа с таблицами стран и воздушных судов через psycopg2."""

    def __init__(self, config: Mapping):
        """Сохранить параметры подключения."""
        self._config = dict(config)

    def initialize(self) -> None:
        """Создать таблицы, если их ещё нет."""
        with closing(psycopg2.connect(**self._config)) as connection, connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS countries (
                        name TEXT PRIMARY KEY,
                        south DOUBLE PRECISION NOT NULL,
                        north DOUBLE PRECISION NOT NULL,
                        west DOUBLE PRECISION NOT NULL,
                        east DOUBLE PRECISION NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS aeroplanes (
                        icao24 VARCHAR(6) PRIMARY KEY,
                        callsign TEXT,
                        origin_country TEXT NOT NULL,
                        velocity DOUBLE PRECISION,
                        altitude DOUBLE PRECISION
                    );
                    CREATE TABLE IF NOT EXISTS country_aircraft (
                        country TEXT REFERENCES countries(name) ON DELETE CASCADE,
                        icao24 VARCHAR(6) REFERENCES aeroplanes(icao24) ON DELETE CASCADE,
                        PRIMARY KEY (country, icao24)
                    );
                """)

    def replace_snapshot(self, snapshot: dict[str, tuple[tuple, list[Aircraft]]]) -> None:
        """Атомарно заменить данные результатом полной загрузки."""
        countries = [(name, *bounds) for name, (bounds, _) in snapshot.items()]
        aircraft = {}
        relations = set()
        for country, (_, planes) in snapshot.items():
            for plane in planes:
                if plane.on_ground:
                    continue
                aircraft[plane.icao24] = (
                    plane.icao24, plane.callsign, plane.origin_country, plane.velocity, plane.altitude,
                )
                relations.add((country, plane.icao24))
        with closing(psycopg2.connect(**self._config)) as connection, connection:
            with connection.cursor() as cursor:
                cursor.execute("TRUNCATE country_aircraft, aeroplanes, countries")
                if countries:
                    execute_values(cursor, "INSERT INTO countries VALUES %s", countries)
                if aircraft:
                    execute_values(cursor, "INSERT INTO aeroplanes VALUES %s", list(aircraft.values()))
                    execute_values(cursor, "INSERT INTO country_aircraft VALUES %s", sorted(relations))

    def _query(self, query: str, params: tuple = ()) -> list[tuple]:
        """Выполнить SQL-запрос и вернуть строки."""
        with closing(psycopg2.connect(**self._config)) as connection:
            with connection.cursor() as cursor:
                cursor.execute(query, params)
                return cursor.fetchall()

    def get_countries_and_aeroplanes_count(self) -> list[tuple]:
        """Вернуть все страны и количество судов в каждом прямоугольнике."""
        return self._query("""
            SELECT c.name, COUNT(ca.icao24)
            FROM countries c LEFT JOIN country_aircraft ca ON c.name = ca.country
            GROUP BY c.name ORDER BY c.name
        """)

    def get_all_aeroplanes(self) -> list[tuple]:
        """Вернуть все уникальные суда и их характеристики."""
        return self._query("SELECT * FROM aeroplanes ORDER BY icao24")

    def get_avg_speed(self) -> float | None:
        """Вычислить среднюю скорость по известным измерениям."""
        return self._query("SELECT AVG(velocity) FROM aeroplanes")[0][0]

    def get_aeroplanes_with_higher_speed(self) -> list[tuple]:
        """Выбрать суда со скоростью выше средней."""
        return self._query("""
            SELECT * FROM aeroplanes
            WHERE velocity > (SELECT AVG(velocity) FROM aeroplanes)
            ORDER BY velocity DESC, icao24
        """)

    def get_aeroplanes_with_keyword(self, keyword: str) -> list[tuple]:
        """Найти позывные, содержащие буквальную подстроку без учёта регистра."""
        return self._query(
            "SELECT * FROM aeroplanes WHERE strpos(lower(callsign), lower(%s)) > 0 ORDER BY icao24",
            (keyword,),
        )
