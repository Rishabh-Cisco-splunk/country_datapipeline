from pathlib import Path

from matplotlib.figure import Figure
from matplotlib.ticker import StrMethodFormatter
import pandas as pd
import requests
from pydantic import TypeAdapter

from models import Country

OUTPUT = Path(__file__).resolve().parent
URL = "http://127.0.0.1:8000/countries"


def fetch_countries() -> pd.DataFrame:
    response = requests.get(URL, timeout=15)
    response.raise_for_status()
    countries = TypeAdapter(list[Country]).validate_python(response.json())
    if not countries:
        raise ValueError("No countries returned. Run database.py to import data first.")
    return pd.DataFrame(
        [country.model_dump() for country in countries],
        columns=["name", "capital", "population", "area"],
    )


def save_plot(frame: pd.DataFrame) -> None:
    figure = Figure(figsize=(10, 6), layout="constrained")
    axes = figure.subplots()
    axes.scatter(frame["population"], frame["area"], s=70, color="#087f8c",
                 edgecolors="white", alpha=0.85)
    axes.set_title("Population vs Area of Countries", pad=15)
    axes.set_xlabel("Population")
    axes.set_ylabel("Area (sq. km)")
    # Unlike a log scale, symlog can display Antarctica's zero population.
    axes.set_xscale("symlog", linthresh=10000)
    axes.set_yscale("symlog", linthresh=100)
    for axis in (axes.xaxis, axes.yaxis):
        axis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    axes.set_axisbelow(True)
    axes.grid(alpha=0.3)
    figure.savefig(OUTPUT / "population_vs_area.png", dpi=150)


def main() -> None:
    frame = fetch_countries()
    print(frame.to_string(index=False))
    frame.to_csv(OUTPUT / "exported_countries.csv", index=False)
    save_plot(frame)
    print(f"Saved exported_countries.csv and population_vs_area.png in {OUTPUT}")


if __name__ == "__main__":
    try:
        main()
    except (requests.RequestException, ValueError, OSError) as error:
        raise SystemExit(f"Client failed: {error}") from error
