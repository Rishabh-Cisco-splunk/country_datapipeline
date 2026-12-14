import logging
import sqlite3
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from database import CountryDatabaseManager
from models import Country, CountryDetails

manager = CountryDatabaseManager()


@asynccontextmanager
async def lifespan(app: FastAPI):
    manager.create_table()
    yield


app = FastAPI(title="Country Data API", lifespan=lifespan)


@app.exception_handler(sqlite3.Error)
async def database_error(request: Request, error: sqlite3.Error):
    logging.exception("Database operation failed", exc_info=error)
    return JSONResponse(status_code=500, content={"detail": "Database operation failed"})


@app.get("/countries")
def list_countries() -> list[Country]:
    return manager.get_all_countries()


@app.get("/countries/{country_name}")
def get_country(country_name: str) -> Country:
    country = manager.get_country_by_name(country_name)
    if country is None:
        raise HTTPException(404, "Country not found")
    return country


@app.post("/countries", status_code=201)
def create_country(country: Country) -> Country:
    try:
        manager.insert_country(country)
    except sqlite3.IntegrityError as error:
        if "UNIQUE constraint failed: countries.name" not in str(error):
            raise
        raise HTTPException(409, "Country already exists") from error
    return country


@app.put("/countries/{country_name}")
def update_country(country_name: str, details: CountryDetails) -> Country:
    if not manager.update_country(country_name, details):
        raise HTTPException(404, "Country not found")
    return Country(name=country_name, **details.model_dump())


@app.delete("/countries/{country_name}")
def delete_country(country_name: str) -> dict[str, str]:
    if not manager.delete_country(country_name):
        raise HTTPException(404, "Country not found")
    return {"deleted": country_name}
