import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path

from models import Country, CountryDetails

DB_PATH = Path(__file__).with_name("countries.db")
INSERT = """
    INSERT INTO countries (name, capital, population, area)
    VALUES (:name, :capital, :population, :area)
"""


class CountryDatabaseManager:
    def __init__(self, path: Path = DB_PATH):
        self.path = path

    @contextmanager
    def connection(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.row_factory = sqlite3.Row
            yield db

    def create_table(self) -> None:
        with self.connection() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS countries (
                    name TEXT PRIMARY KEY NOT NULL,
                    capital TEXT NOT NULL,
                    population INTEGER NOT NULL,
                    area REAL NOT NULL
                )
            """)

    def seed(self, countries: list[Country]) -> int:
        with self.connection() as db:
            cursor = db.executemany(
                INSERT + " ON CONFLICT(name) DO NOTHING",
                [country.model_dump() for country in countries],
            )
            return cursor.rowcount

    def insert_country(self, country: Country) -> None:
        with self.connection() as db:
            db.execute(INSERT, country.model_dump())

    def get_all_countries(self) -> list[Country]:
        with self.connection() as db:
            rows = db.execute("SELECT * FROM countries ORDER BY rowid")
            return [Country(**dict(row)) for row in rows]

    def get_country_by_name(self, name: str) -> Country | None:
        with self.connection() as db:
            row = db.execute("SELECT * FROM countries WHERE name = ?", (name,)).fetchone()
            return Country(**dict(row)) if row else None

    def update_country(self, name: str, details: CountryDetails) -> bool:
        with self.connection() as db:
            cursor = db.execute(
                "UPDATE countries SET capital = ?, population = ?, area = ? WHERE name = ?",
                (details.capital, details.population, details.area, name),
            )
            return cursor.rowcount == 1

    def delete_country(self, name: str) -> bool:
        with self.connection() as db:
            return db.execute("DELETE FROM countries WHERE name = ?", (name,)).rowcount == 1


if __name__ == "__main__":
    from requests import RequestException
    from scraper import scrape_countries

    manager = CountryDatabaseManager()
    try:
        records = scrape_countries()
        manager.create_table()
        added = manager.seed(records)
        print(f"Inserted {added}; already present: {len(records) - added}.")
    except (RequestException, ValueError, sqlite3.Error) as error:
        raise SystemExit(f"Import failed: {error}") from error
