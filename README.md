# SkyRecord Weather

**Built by Per Peter Badasu** for the Product Manager Accelerator backend engineering assessment.

SkyRecord Weather is a persistence-first weather app. A user can search a town, city, postcode, landmark, or GPS coordinate, choose a date range, fetch daily temperatures plus current conditions, and save the result. Every saved record can be read, filtered, updated, refreshed, deleted, and exported as JSON, CSV, XML, Markdown, or PDF.

The app also includes a single-page UI served by FastAPI, an OpenAPI/Swagger interface at `/docs`, fuzzy location resolution, air quality enrichment, an OpenStreetMap map, and YouTube discovery.

## Product Manager Accelerator

Product Manager Accelerator (PMA) is a global career accelerator for product managers. It helps aspiring and experienced PMs land roles, level up their product craft, and build standout portfolios through mentorship, real-world projects, and an active alumni network.

- LinkedIn: https://www.linkedin.com/company/product-manager-accelerator/

## Feature map

| Requirement | Implementation |
| --- | --- |
| User enters any location | City/town names, ZIP/postal codes, landmarks, free text, and `lat,lon` coordinates. Open-Meteo geocoding is tried first, then Nominatim (OpenStreetMap) as a fuzzy/landmark fallback. |
| Current weather | Open-Meteo forecast `current` endpoint: temperature, apparent temperature, humidity, precipitation, wind speed/direction, WMO condition code. |
| Clear weather display | Single-page UI with current-condition cards, daily table, range stats, map, videos, notes, and export buttons. |
| CREATE | `POST /api/weather`: validates dates, resolves location, fetches daily temperatures for the range, stores the full record in SQL. |
| READ | `GET /api/weather` with pagination and search, `GET /api/weather/{id}`, and the UI list of prior records. |
| UPDATE | `PUT`/`PATCH /api/weather/{id}`: edit location, dates, or notes. Location/date changes re-resolve the place and refetch weather; notes-only edits make no external call. |
| DELETE | `DELETE /api/weather/{id}` with cascade delete of daily rows. |
| Validation | ISO date validation, start <= end, max range, archive floor, forecast horizon, coordinate bounds, empty locations, Pydantic schema validation, structured error responses. |
| Database | SQLAlchemy 2 models, constraints, indexes, cascading foreign key, Alembic migration, SQLite locally, PostgreSQL in Docker. |
| Extra API integration | Air quality (Open-Meteo Air Quality), maps (OpenStreetMap/Nominatim), YouTube search (and optional YouTube Data API), sunrise/sunset. |
| Export | JSON, CSV, XML, Markdown, PDF (ReportLab). Exports are generated from database records, not from a fresh live API call. |

## Tech stack

- Python 3.11 (tested with the `transact` pyenv environment)
- FastAPI + Pydantic v2
- SQLAlchemy 2 + Alembic
- SQLite locally; PostgreSQL 16 in Docker Compose
- httpx for upstream APIs
- ReportLab for PDF generation
- pytest + Ruff

## Project structure

```text
.
├── alembic/                 # migration environment and initial migration
├── api/                     # HTTP layer: dependencies, router, routes
├── config/                  # settings and logging config
├── constant/                # app text, WMO codes, export constants
├── controller/              # use-case orchestration and CRUD
├── core/                    # database engine/session, logging, paths
├── error/                   # application exceptions
├── handler/                 # upstream API handlers + exception handlers
├── model/                   # SQLAlchemy models
├── schema/                  # Pydantic request/response/domain schemas
├── script/                  # seed script
├── tests/                   # pytest suite
├── tools/                   # serializers/exporters
├── util/                    # dates, text, HTTP helpers
├── alembic.ini
├── docker-compose.yaml
├── Dockerfile
├── main.py
├── poetry.lock
├── poetry.toml
├── pyproject.toml
└── README.md
```

The `service`, `consumer`, `scheduler`, `static`, and `templates` folders are intentionally not part of this layout. Weather and location logic lives in `handler/`; CRUD/use-case orchestration lives in `controller/`; the UI is a single inline HTML page in `api/routes/pages.py`.

## Quick start (pyenv + transact)

```bash
pyenv activate transact
python -m pip install --upgrade pip poetry
poetry install

# optional: copy defaults and adjust
cp .env.example .env

poetry run python -m uvicorn main:app --reload
```

`poetry.toml` sets `virtualenvs.create = false`, so Poetry installs into the active `transact` pyenv environment instead of creating a separate virtualenv.

Open:

- UI: http://localhost:8000
- Swagger: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- Health: http://localhost:8000/api/health

On startup, `AUTO_CREATE_TABLES=true` creates the SQLite tables if they do not exist. For migrations:

```bash
poetry run python -m alembic upgrade head
```

> If you start the app with auto-create enabled and later want to use Alembic on the same database, run `poetry run python -m alembic stamp head` once (or start from a fresh database).


## Docker

```bash
docker compose up --build
```

Compose starts PostgreSQL, runs Alembic migrations, then starts Uvicorn on port 8000. Local SQLite is not used in the container.

## Configuration

Copy `.env.example` to `.env`. The most useful variables are:

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///./weather.db` | SQLAlchemy URL. `postgresql://` is normalized to the psycopg driver. |
| `AUTO_CREATE_TABLES` | `true` | Create tables on startup. Set `false` when using Alembic/Docker. |
| `OWNER_NAME` | `Per Peter Badasu` | Shown in the UI, exports, and PDFs. |
| `OWNER_LINKEDIN` | profile URL | Shown in the app metadata. |
| `MAX_RANGE_DAYS` | `366` | Maximum inclusive date range. |
| `MAX_FORECAST_DAYS` | `16` | Forecast horizon accepted by validation. |
| `YOUTUBE_API_KEY` | empty | Optional. When set, the media endpoint returns real YouTube videos instead of only search links. |
| `LOG_LEVEL` | `INFO` | Root log level. |

## API examples

Create a record:

```bash
curl -X POST http://localhost:8000/api/weather \
  -H "Content-Type: application/json" \
  -d '{
    "location": "New York",
    "start_date": "2026-11-14",
    "end_date": "2026-11-20",
    "notes": "Demo for PM Accelerator"
  }'
```

Coordinates are accepted directly:

```bash
curl -X POST http://localhost:8000/api/weather \
  -H "Content-Type: application/json" \
  -d '{"location": "48.8584,2.2945", "start_date": "2026-11-14", "end_date": "2026-11-20"}'
```

Read, filter, update, delete:

```bash
curl "http://localhost:8000/api/weather?limit=10&offset=0"
curl "http://localhost:8000/api/weather?search=London"
curl "http://localhost:8000/api/weather/1"

curl -X PATCH http://localhost:8000/api/weather/1 \
  -H "Content-Type: application/json" \
  -d '{"notes": "Customer demo"}'

curl -X DELETE http://localhost:8000/api/weather/1
```

Location search and media:

```bash
curl "http://localhost:8000/api/locations/search?q=Eiffel%20Tower&limit=5"
curl "http://localhost:8000/api/weather/1/media"
```

Exports:

```bash
curl -OJ "http://localhost:8000/api/weather/1/export?format=json"
curl -OJ "http://localhost:8000/api/weather/1/export?format=csv"
curl -OJ "http://localhost:8000/api/weather/1/export?format=xml"
curl -OJ "http://localhost:8000/api/weather/1/export?format=markdown"
curl -OJ "http://localhost:8000/api/weather/1/export?format=pdf"
```

## Endpoint summary

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/` | Single-page UI |
| `GET` | `/docs` | Swagger UI |
| `GET` | `/api/health` | Healthcheck |
| `GET` | `/api/locations/search?q=` | Fuzzy location suggestions |
| `POST` | `/api/weather` | Create a weather record |
| `GET` | `/api/weather` | List/filter records with pagination |
| `GET` | `/api/weather/{id}` | Read a record with daily rows |
| `PUT` | `/api/weather/{id}` | Update a record |
| `PATCH` | `/api/weather/{id}` | Partial update |
| `DELETE` | `/api/weather/{id}` | Delete a record |
| `POST` | `/api/weather/{id}/refresh` | Refresh current conditions and air quality |
| `GET` | `/api/weather/{id}/export?format=` | Export JSON/CSV/XML/Markdown/PDF |
| `GET` | `/api/weather/{id}/media` | Map and YouTube links |

## Data and validation decisions

- **Weather source split:** dates up to six days ago use the Open-Meteo Archive API; recent and future dates use the Forecast API. The two sets are merged by date.
- **Location resolution:** Open-Meteo geocoding handles cities and postcodes; Nominatim handles landmarks and is also the fallback for fuzzy text. Coordinates are parsed directly and reverse-geocoded for a readable label.
- **Date validation:** start must be on or before end, the range cannot exceed `MAX_RANGE_DAYS`, the start cannot precede the archive floor, and the end cannot exceed the forecast horizon.
- **Database shape:** a `weather_records` parent row stores location, range, current snapshot, air quality, and notes; `weather_daily` stores one row per day with max/min/mean temperature, precipitation, weather code, sunrise, and sunset. The foreign key cascades on delete.
- **Export source:** exports are built from SQLAlchemy objects, so they reflect exactly what is stored, including manual note edits and refreshed snapshots.

## Tests and lint

```bash
poetry run python -m pytest
poetry run python -m ruff check .
poetry run python -m ruff format --check .
```

The test suite uses an in-memory SQLite database and fake external handlers, so it does not call the network.

## Seed data

```bash
poetry run python -m script.seed
```

The seed script creates three example records (New York, ZIP 10001, Eiffel Tower) if the database is empty. It uses the real external APIs, so it needs network access.

## Demo video

Add the viewable demo URL here before submitting:

```text
Demo video: <Google Drive / YouTube / Vimeo URL>
```

Suggested demo flow: show the UI, create a record with a landmark, show the stored daily table, edit the notes, update the location, refresh current conditions, export a PDF/CSV, show the DB rows via `GET /api/weather`, then delete the record.

## Notes and limitations

- Open-Meteo forecast support is limited to roughly 16 days ahead; archive data begins in 1940.
- Nominatim usage is rate-limited. The app calls it only for fallback searches and reverse geocoding.
- There is no authentication or row-level security, by design, per the assessment.
- `AUTO_CREATE_TABLES` is convenient for local review. Use Alembic (`poetry run python -m alembic upgrade head`) for Postgres/Docker.
- The YouTube Data API is optional. Without a key, the app provides a YouTube search link and still satisfies the video-discovery integration.

## License

MIT
