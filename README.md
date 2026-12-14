# Country Data Pipeline & Analytics System

The scraper reads the first 20 countries in page order. A database manager
stores them in SQLite, using each country's name as its unique key. FastAPI
provides an HTTP interface so the client can request the data without opening
the database. The client turns the response into a table, a CSV and a plot.

## Phase 1: Set up Python

Open the repository root in VS Code and choose **Terminal > New Terminal**.
The database, CSV and chart are generated locally in Phases 3, 5 and 6;
they are not included in the repository.
Use Python 3.10 or newer. A virtual environment keeps packages local to this
project. Create it once; activate it each time you open a new terminal.

Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS:

```sh
python3 -m venv .venv
source .venv/bin/activate
```

Then on either platform:

```sh
python -c "import sys; print(sys.executable)"
python -m pip install -r requirements.txt
python -m pip check
python -c "import requests, bs4, pandas, fastapi, uvicorn, matplotlib, sqlite3; print('Ready')"
```

Check that the first command points inside this folder's `.venv` before
installing. `python -m pip` installs into the environment of that Python.
Expect `No broken requirements found` and `Ready`.

If PowerShell blocks activation, use `.\.venv\Scripts\python.exe` instead of
`python` in those commands. If VS Code reports missing imports, run
**Python: Select Interpreter** and select this folder's `.venv`.

| Library | Role |
| --- | --- |
| requests | Downloads the web page and later asks the API for data. |
| beautifulsoup4 (imported as bs4) | Finds country fields in HTML. |
| sqlite3 (included with Python) | Reads and writes the local database. |
| FastAPI | Maps HTTP requests to Python functions. |
| Pydantic | Checks that records have the expected fields and types. |
| Uvicorn | Runs the server that listens for HTTP requests. |
| pandas | Organizes records into a DataFrame and writes CSV. |
| Matplotlib | Draws and saves the population versus area scatter plot. |

## Phase 2: Inspect the source and scrape

Run these commands from this directory with the environment active.

```sh
python scraper.py
```

Open [the source](https://www.scrapethissite.com/pages/simple/) and inspect
Andorra in the browser. Each `div.country` contains an `h3.country-name`
and three spans: `.country-capital`, `.country-population` and `.country-area`.
In [scraper.py](scraper.py), `scrape_countries()` downloads the HTML with a
20-second request timeout and checks the HTTP status. `parse_countries()`
selects the first 20 blocks in page order. `field()` looks inside one block
at a time so its capital cannot accidentally come from the next country.

`int()` converts population to a whole number; `float()` understands decimal
and scientific notation. Antarctica's `1.4E7` means 14,000,000 square km.
Its capital is the source string `"None"`, not a missing HTML element.
[models.py](models.py) shares validation across the scraper, API and client.
It rejects empty names, blank capitals, negative numbers and non-finite areas.
A malformed record stops the import rather than substituting country 21.

## Phase 3: Store records in SQLite

```sh
python database.py
```

This command runs the scraper itself; the Phase 2 preview is optional.
[database.py](database.py) creates `countries.db` beside the script.
`CountryDatabaseManager` groups the SQL operations in one class. Each call
opens a connection, commits on success, rolls back on failure and closes it.
SQL placeholders keep values separate from commands, even for names with quotes.

| Method | What it does |
| --- | --- |
| `create_table()` | Creates `countries` if absent. `name` is the unique primary key; capital is text, population an integer and area a real number. |
| `seed(countries)` | Imports the batch in one transaction. Repeating it skips existing names to preserve edits; it does not refresh or delete rows. |
| `insert_country(country)` | Inserts one record. A duplicate key raises an integrity error. |
| `get_all_countries()` | Returns records in insertion order using SQLite's row ID. |
| `get_country_by_name(name)` | Finds an exact match or returns Python `None`. |
| `update_country(name, details)` | Replaces all three non-key fields; returns false if no row matched. |
| `delete_country(name)` | Removes the matching row and reports whether it existed. |

Check the count and schema without installing a database viewer:

```sh
python -c "import sqlite3; db=sqlite3.connect('countries.db'); print(db.execute('SELECT COUNT(*) FROM countries').fetchone()); print(db.execute('PRAGMA table_info(countries)').fetchall()); db.close()"
```

Expect `(20,)` on a fresh import. The last number in the `name` tuple is
`1`, marking it as the primary key.

## Phase 4: Serve the data and try CRUD

In terminal 1, start Uvicorn and leave it running:

```sh
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

`main:app` means the `app` object in [main.py](main.py). Starting the API
creates the table if needed but does not download data. The routes call the
manager and FastAPI converts the results to JSON.

Open [Swagger UI](http://127.0.0.1:8000/docs). For each step expand the
route, click **Try it out**, enter the values, then click **Execute**.

1. `GET /countries`: expect 200 and a JSON array of 20 objects.
2. `GET /countries/{country_name}`: enter `United Arab Emirates` without
   quotes. Expect 200 and `Abu Dhabi`. Swagger encodes spaces as `%20`.
3. `POST /countries`: use the body below. Expect 201, then 409 if repeated.

   ```json
   {"name":"Test Country","capital":"Town","population":100,"area":12.5}
   ```

4. `PUT /countries/{country_name}`: enter `Test Country` and send the body
   below. The name stays in the path because it is the key. Expect 200;
   use GET to confirm the new values.

   ```json
   {"capital":"New Town","population":120,"area":15.0}
   ```

5. `DELETE /countries/{country_name}`: enter `Test Country`. Expect 200,
   then 404 on another GET, PUT or DELETE for that name.

## Phase 5: Fetch JSON and export CSV

In terminal 2, open the same folder, activate the same environment as in
Phase 1 and run:

```sh
python client.py
```

In [client.py](client.py), `fetch_countries()` requests
`http://127.0.0.1:8000/countries` with a 15-second timeout. It checks the
status and validates the JSON list before building a pandas DataFrame
(a table with named columns). An empty or invalid response stops the export.
`index=False` keeps pandas' row numbers out of `exported_countries.csv`.
The client never opens SQLite.

## Phase 6: Read the scatter plot

The same client command calls `save_plot()` with that DataFrame. Each point
in `population_vs_area.png` represents one country. Moving right means more
people; moving up means more area. The axes are linear near zero and
logarithmic above 10,000 people and 100 square km. This keeps zero visible
and lets small and large countries share a chart. Similar points can overlap.
Run the client again after API changes. Stop Uvicorn with Ctrl+C when done.

## Final checklist

- [ ] The scraper prints 20 distinct records, from Andorra to Belgium.
- [ ] SQLite has 20 rows with `name` as its primary key.
- [ ] All five Swagger operations work and the test country is removed.
- [ ] The client prints the API records and writes 20 CSV rows plus the header `name,capital,population,area`.
- [ ] The PNG opens with the title **Population vs Area of Countries**, labeled axes and gridlines.

## Troubleshooting

- **HTTP timeout or missing field:** check connectivity and compare the
  failing record's HTML with the selectors before retrying the import.
- **Connection refused:** keep terminal 1 running on port 8000. If the
  port is occupied, stop your previous server before restarting it.
- **422:** check Swagger's `detail` field. Send JSON numbers without quotes,
  include all required fields and omit `name` from PUT bodies.
- **500:** inspect the server terminal for SQLite errors. Check write
  access and close any editor holding an open database transaction.
- **CSV permission denied:** close the file in Excel and rerun the client.
- **Capital appears blank on CSV reload:** pandas interprets `None` as a
  missing value by default. Use `pd.read_csv("exported_countries.csv", keep_default_na=False)`.
