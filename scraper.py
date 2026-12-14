import requests
from bs4 import BeautifulSoup, Tag

from models import Country

URL = "https://www.scrapethissite.com/pages/simple/"
LIMIT = 20


def field(block: Tag, key: str) -> str:
    element = block.select_one(f".country-{key}")
    if element is None:
        raise ValueError(f"Missing {key} element")
    return element.get_text(strip=True)


def parse_countries(html: bytes) -> list[Country]:
    blocks = BeautifulSoup(html, "html.parser").select("div.country", limit=LIMIT)
    if len(blocks) != LIMIT:
        raise ValueError(f"Expected {LIMIT} countries, found {len(blocks)}")

    countries = []
    for position, block in enumerate(blocks, start=1):
        try:
            country = Country(
                name=field(block, "name"),
                capital=field(block, "capital"),
                population=int(field(block, "population")),
                area=float(field(block, "area")),
            )
        except ValueError as error:
            raise ValueError(f"Invalid country at position {position}: {error}") from error
        countries.append(country)
    if len({country.name for country in countries}) != LIMIT:
        raise ValueError("Duplicate country names in the first 20 records")
    return countries


def scrape_countries() -> list[Country]:
    response = requests.get(URL, timeout=20)
    response.raise_for_status()
    return parse_countries(response.content)


if __name__ == "__main__":
    try:
        for record in scrape_countries():
            print(record.model_dump())
    except (requests.RequestException, ValueError) as error:
        raise SystemExit(f"Scraping failed: {error}") from error
