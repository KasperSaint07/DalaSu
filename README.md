# DalaSu

Machine learning irrigation advisor for small farms in Kazakhstan.

> Development of a machine learning-based application to optimize irrigation and assist small-scale farmers in Kazakhstan.

**Status:** pre-defense 1. FAO-56 baseline and ML-only models are implemented and compared on a held-out test period; pre-defense 1 documentation (sections 1–11) is in `docs/`.

## About

DalaSu estimates how much water a field loses to evapotranspiration and recommends when and how much to irrigate. It combines the FAO-56 Penman-Monteith water balance with machine learning (Random Forest, XGBoost), using weather data now and Sentinel-2 NDVI in the next phase. No soil-moisture sensors are needed.

The method is being validated against eddy-covariance measurements (AmeriFlux US-Ne2). The application targets smallholder farmers in southern Kazakhstan.

## Problem and users

- **Problem:** small farms often irrigate by schedule or by eye, which wastes water or costs yield. Existing tools rely on sensors or paid subscriptions.
- **Users:** smallholder and medium farmers (primary); advisors and cooperatives (secondary).
- **Expected outcomes:** a validated comparison of FAO-56, ML-only and hybrid models; a backend and mobile prototype; documentation and a paper draft.

## Team

| | Role |
|---|---|
| Madiyar Amanzhol | FAO-56 model, evaluation |
| Aldiyar Amangeldi | Data pipeline, ML models |
| Kuralay Makhmetova | Supervisor |

## Planned stack

Python, FastAPI, PostgreSQL, Flutter, scikit-learn, XGBoost, Google Earth Engine, Open-Meteo, SoilGrids. PostGIS is an optional extension for future field geometry and spatial queries.

### Flutter client (Android + Web)

The initial client now lives in [src/frontend](src/frontend/README.md): responsive
routing, API transport, health connectivity, blue Material 3 themes and ru/kk
localization. Login/registration UI and agricultural workflows remain separate
tasks. See its README for SDK version, emulator/Web commands, CORS and checks.

FastAPI, PostgreSQL, and Flutter were confirmed on 2026-10-22. The backend foundation and initial Android/Web client are implemented; complete agricultural workflows remain pending. See the [technology comparison](docs/05-technology-comparison.md) for alternatives and tradeoffs.

## Links

- [Task tracker (YouTrack)](https://dalasu.youtrack.cloud/projects/DAL)
- [Design file (Figma)](https://www.figma.com/design/LNJk5OnjblriAknZx3etPN/)
- [Mobile prototype](https://www.figma.com/proto/LNJk5OnjblriAknZx3etPN/DalaSu?node-id=2-3324&starting-point-node-id=2%3A3324&scaling=scale-down)
- [Web prototype](https://www.figma.com/proto/LNJk5OnjblriAknZx3etPN/DalaSu?node-id=2-3660&starting-point-node-id=2%3A3660&scaling=scale-down)
- Submission tag: `prob-period-1`

## Documentation

Pre-defense 1 documents are in `docs/`. Diagram sources are in `diagrams/`. Decision records are in `docs/adr/`.

| # | Document |
|---|---|
| 1 | [Project proposal](docs/01-project-proposal.md) |
| 2 | [Evidence of relevance](docs/02-evidence-of-relevance.md) |
| 3 | [Literature review](docs/03-literature-review.md) |
| 4 | [Existing systems comparison](docs/04-existing-systems-comparison.md) |
| 5 | [Technology comparison](docs/05-technology-comparison.md) |
| 6 | [Requirements specification](docs/06-requirements.md) |
| 7 | Architecture and diagrams |
| 8 | [UX and prototype](docs/08-prototype.md) |
| 9 | [Verification and evaluation plan](docs/09-verification-and-evaluation-plan.md) |
| 10 | [Project management and risks](docs/10-project-management-and-risks.md) |
| 11 | [Supervisor feedback](docs/11-supervisor-feedback.md) |
| 16 | [Database schema](docs/16-database-schema.md) |
| 17 | [API contract](docs/17-api-contract.md) |
| 18 | [Crop catalog (FAO-56)](docs/18-crop-catalog.md) |
| 19 | [FAO-56 calculation rules](docs/19-fao56-calculation-rules.md) |


Diagram sources (PlantUML) are in [`diagrams/`](diagrams/).

- [ADR 0001: FastAPI backend](docs/adr/0001-use-fastapi-for-backend.md)
- [ADR 0002: PostgreSQL storage](docs/adr/0002-use-postgresql-for-storage.md)
- [ADR 0003: Flutter mobile client](docs/adr/0003-use-flutter-for-mobile.md)
- [ADR 0004: ET0 versus observed actual ET](docs/adr/0004-compare-et0-with-observed-et.md)

## Application database

The [PostgreSQL schema design](docs/16-database-schema.md) defines users, fields,
crops, soil, plantings, weather, recommendations and irrigation logs.
See the [ER diagram](diagrams/database.svg) and
[initial SQL migration](db/migrations/001_initial_schema.sql).
Alembic revision `0001` applies this schema; revision `0002`
([SQL](db/migrations/002_users_is_active.sql)) adds `users.is_active`; revision `0003`
([SQL](db/migrations/003_seed_crops.sql)) seeds the [crop catalog](docs/18-crop-catalog.md)
`fao56-kz-v1` (7 crops); revision `0004`
([SQL](db/migrations/004_plantings_balance_start_date.sql)) adds `plantings.balance_start_date`. Docker Compose runs a one-shot
`migrate` service after PostgreSQL is healthy and starts the API only after
migration succeeds. The backend connects through a managed connection pool.

The [API contract v1](docs/17-api-contract.md) defines the planned endpoints,
request/response examples, authentication, validation, and retry behavior for
the FastAPI backend and Flutter client. Accounts, the crop catalog, and creating and reading fields, soil and
plantings are implemented; changing fields and seasons, weather, recommendations and the
irrigation journal remain pending.

## Backend development

### Backend structure

```text
src/backend/
  main.py                              ASGI entry point (app instance)
  application.py                       application factory and component registration
  lifespan.py                          application startup and shutdown
  config.py                            environment settings (also used by Alembic)
  routes/
    routes.py                          composes routers: public (auth) and protected /api/v1
    health.py                          operational health endpoints
    auth.py                            public register/login endpoints
    crops.py                           crop catalog list (paginated)
    fields.py                          fields and soil versions (create, read, list)
    plantings.py                       planting seasons (create, read, list)
    users.py                           current-account read/update endpoints (protected)
  dependencies/
    service_container.py               creates reusable repositories and services
    service_dependencies.py            provides existing services through Depends
    auth_dependencies.py               CurrentUser, ProtectedRoute, get_current_(active_)user
  services/
    health_check_service.py            application readiness policy
    auth_service.py                    registration, login and token-to-user resolution
    password_hasher.py                 Argon2 password hashing (pwdlib)
    token_service.py                   JWT access tokens (PyJWT, HS256)
    user_service.py                    current-account profile updates
    crop_service.py                    crop catalog pages
    field_service.py                   fields and soil versions
    planting_service.py                planting seasons and their rules
    clock.py                           injectable time, field-local dates
    ownership.py                       owner-scoped lookups: require_found → 404
  repositories/
    database_health_repository.py      PostgreSQL availability/schema probe
    user_repository.py                 user account queries
    crop_repository.py                 crop catalog keyset queries
    field_repository.py                fields, soil and the field row lock
    planting_repository.py             planting seasons
    connection.py                      one transaction per operation
  database/connection_pool.py          database pool configuration and creation
  modules/{auth,fields,plantings,weather,recommendations,journal}/
    models.py                          domain-owned ORM models
    schemas.py                         domain-owned creation/update/read contracts
  database/base.py                     single shared declarative base
  database/model_registry.py           loads all eight models for Alembic
  models/entities.py                   compatibility exports for previous imports
  schemas/
    base.py                            shared validation types and PATCH rules
    entities.py                        compatibility exports for previous imports
    pagination.py                      limit/cursor parameters and opaque cursors
  responses/
    health_check_response.py            Pydantic health response
    token_response.py                   Pydantic login token response
    page.py                             Page[T] collection envelope
    error_response.py                   Pydantic error response
  middleware/
    failed_request_logging.py           logs failed requests, tracebacks and request IDs
    registration.py                    installs logging middleware and CORS
  exceptions/
    domain.py                          application exceptions
    handlers.py                        maps exceptions to HTTP status codes
    responses.py                       builds consistent JSON error responses
tests/backend/                         routes, services, dependencies, logs and migration tests
```

Request flow: `routes → services → repositories → PostgreSQL`. Current health endpoints
are in `routes/health.py`; `routes/routes.py` only assembles routers. Business endpoints
remain pending. Services contain application rules; repositories execute SQL.

`lifespan.py` opens the pool and builds the dependency container once per application
lifetime. `Depends` providers return those same stateless services for subsequent
requests. Each worker/application has its own container; there is no process-global
cache shared between tests or applications. Repositories retain only the pool and
borrow a connection for each operation. Request-specific state and transactions
must not be stored on shared services or repositories.

`modules/` contains domain-owned SQLAlchemy entities for the eight existing database tables.
Each entity declares its foreign keys in `__table_args__`, including composite
keys enforcing field/planting/date consistency. Importing `backend.database.model_registry`
assembles all tables; `backend.models` retains compatible exports. Pydantic schemas in
each domain's `schemas.py`
validate creation, allowed updates and read projections (`from_attributes=True`).
`responses/` contains the existing health and error HTTP response envelopes.
The health repository continues to use Psycopg; ORM entities do not create tables at
startup. Alembic remains responsible for schema changes and uses the entity metadata
for migration generation. The integration test checks model/migration agreement and
an ORM insert/read against PostgreSQL.

Entity validation rejects unknown properties, nonfinite numbers, invalid numeric
precision/ranges, empty text, invalid email addresses and unknown IANA time zones.
Dates use `YYYY-MM-DD`; timestamps require an offset and normalize to UTC. Numeric
measurements remain `Decimal` in Python and serialize as JSON numbers; identifiers
serialize as decimal strings. Passwords use `SecretStr`, are not trimmed, and are
excluded from model dumps. User read projections never include password hashes.

PATCH schemas reject empty updates and distinguish omitted properties from explicit
null. Apply patches with `model_dump(exclude_unset=True)`. Only permitted nullable
properties may be cleared. An omitted irrigation efficiency must be resolved by the
service from the planting before persistence. Immutable soil/crop versions have no
update schemas. The schema classes do not implement business endpoints themselves.

Crop creation and weather ingestion schemas are internal. `RecommendationRequest`
is the client calculation input; `RecommendationCreate` and `RecommendationRecord`
contain internal persistence data, including the private input snapshot, and must
not be exposed as public responses. Derived recommendation/irrigation response fields
(volume, freshness, applicability, revision timestamps) still need their services and
response contracts when business endpoints are implemented.

Validators check relationships between values present in one payload (soil water
content, temperature bounds, planting interval). Existence, ownership, season overlaps,
root-depth/TAW checks and field-local calendar rules require loaded database state and
remain service responsibilities. Closing a planting must compare `PlantingUpdate`
with the stored planting before writing. Uniqueness and foreign keys are enforced by
PostgreSQL; Pydantic does not query the database or replace those constraints.

Failed application requests (4xx/5xx) are logged with method, path, status and request
ID; unexpected exceptions also include a traceback. Query strings and request bodies
are not included in request log messages. CORS handles preflight requests itself.
The existing offline ML modules and their tests remain separate from the backend.

### Adding a backend feature

1. Add the ORM model in the owning domain's `models.py`, inherit the shared
   `database.base.Base`, and import it in `database/model_registry.py` so Alembic
   can discover it. Review the generated migration;
   never call `create_all()` on application startup.
2. Define request/read validation in the owning domain's `schemas.py`. Reuse shared
   types from `schemas/base.py`; put computed HTTP projections in domain `responses.py`
   and common envelopes in `responses/`. Keep database constraints out of schemas.
3. Put database queries in a repository and business decisions in a service.
   Multi-query writes must share one transaction; do not commit each step separately.
   A shared service must never retain a request, user, session or borrowed connection.
4. Wire stateless services in `dependencies/service_container.py` and expose them
   through `service_dependencies.py`. Use request-scoped dependencies for resources
   that must belong to one request.
5. Add a feature router, include it on `protected_v1_router` in `routes/routes.py`
   (see [ownership](#protected-routes-and-resource-ownership)), and test validation,
   service behavior, ownership and persistence under `tests/backend/`.

Models and entity schemas are organized into six domains. Soil belongs to `fields`,
and the crop catalog belongs to `plantings`. Previous `models` and `schemas` exports
remain compatible; new code should import directly from the owning domain.
Common validation stays in `schemas/base.py`. Add domain routers, services and
repositories only when implementing their scenarios. `main.py` remains
the entry point, `application.py` composes the app, and `lifespan.py` coordinates
startup/shutdown and resource cleanup.

### Authentication

Registration and login are public; every other business endpoint requires
`Authorization: Bearer <access_token>` ([API contract](docs/17-api-contract.md)).

| Method | Path | Result |
|---|---|---|
| POST | `/api/v1/auth/register` | `201` User; `409 EMAIL_EXISTS`; `422` invalid data |
| POST | `/api/v1/auth/login` | `200 {"access_token", "token_type": "bearer", "expires_in"}`; `401 INVALID_CREDENTIALS` |
| GET | `/api/v1/users/me` | `200` User; `401 UNAUTHORIZED` |
| PATCH | `/api/v1/users/me` | `200` User; `401 UNAUTHORIZED`; `422` invalid/empty/unknown fields |
| GET, POST | `/api/v1/fields` | `200` Field list; `201` Field |
| GET | `/api/v1/fields/{field_id}` | `200` Field; `404` |
| GET, POST | `/api/v1/fields/{field_id}/soil` | `200` Soil list; `201` Soil; `404`; `409 FIELD_ARCHIVED` |
| GET, POST | `/api/v1/fields/{field_id}/plantings` | `200` Planting list; `201` Planting; `404`; `409 FIELD_ARCHIVED`, `PLANTING_OVERLAP` |
| GET | `/api/v1/fields/{field_id}/plantings/{planting_id}` | `200` Planting; `404` |

- Register with JSON `{"email", "password", "display_name", "language_code"?}`. Email is
  trimmed and lowercased; `display_name` is trimmed, 1–100 characters; `language_code`
  is `ru` (default) or `kk`; passwords are 12–128 characters and are stored only as
  Argon2 hashes (`pwdlib`). Responses never contain passwords or hashes.
- Login takes JSON `{"email", "password"}`. Unknown email, wrong password and an
  inactive account return the same `401`; an unknown email still runs a dummy
  Argon2 check so response time does not reveal registered emails.
- Access tokens are HS256 JWTs (PyJWT) with claims `sub` (user id), `iat`, `exp`.
  There are no refresh tokens: log in again after expiry.
- Missing, malformed, expired or forged tokens, tokens for deleted/inactive users,
  and non-`Bearer` schemes return `401 UNAUTHORIZED` with `WWW-Authenticate: Bearer`.
- `PATCH /api/v1/users/me` changes `display_name` and/or `language_code` (same rules
  as registration). Omitted fields stay unchanged; an empty body, `null`, or any other
  property (email, password, `is_active`, ...) is rejected with `422`.
- In Swagger UI (`/docs`), call login, copy `access_token`, then paste it into
  **Authorize** (HTTP Bearer).

Routes are protected by where they are mounted; see
[Protected routes and resource ownership](#protected-routes-and-resource-ownership).

| Variable | Default | Purpose |
|---|---|---|
| `DALASU_JWT_SECRET_KEY` | none (required by the API) | HMAC signing key, at least 32 characters |
| `DALASU_JWT_ALGORITHM` | `HS256` | Only `HS256` is accepted |
| `DALASU_ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Token lifetime, 1–1440 minutes |

Generate the secret with `python -c "import secrets; print(secrets.token_urlsafe(48))"`
and put it in `.env` (never commit it). The API refuses to start without it; Alembic
does not need it. Changing the secret invalidates all issued tokens.

### Protected routes and resource ownership

**Protected by default.** `routes/routes.py` has two `/api/v1` routers. Only
register/login are on `public_v1_router`. Every other feature router goes on
`protected_v1_router`, whose router-level `ProtectedRoute` dependency rejects missing,
invalid or expired tokens and inactive accounts with `401 UNAUTHORIZED` +
`WWW-Authenticate: Bearer` before any handler, body or path validation runs. A test
calls every `/api/v1` operation without a token and fails if a new route is reachable.

```python
# routes/routes.py
protected_v1_router.include_router(fields_router)
```

A handler that needs the caller declares `user: CurrentUser`
(`Annotated[AuthenticatedUser, Depends(get_current_active_user)]`); FastAPI resolves
it once per request, so this does not repeat the token check. Use `get_current_user`
directly only where inactive accounts must be allowed.

**Owned resources return the same 404 for "missing" and "someone else's".** Filter by
owner in SQL instead of loading a row and checking it afterwards: another user's row
is never loaded, one query suffices, and lists and updates follow the same rule with
no gap between a check and the write. A `None` result goes through `require_found`
(`services/ownership.py`), which raises `ResourceNotFound` → `404 RESOURCE_NOT_FOUND`,
the same body as an unknown URL. Never return `403` or mention ownership in errors/logs.

```python
# routes/fields.py — path IDs use ResourceId: malformed/out-of-range → 422, never queried
@router.get("/{field_id}", response_model=FieldRead)
def read_field(field_id: ResourceId, user: CurrentUser,
               service: Annotated[FieldService, Depends(get_field_service)]):
    return service.get(field_id, user.id)

# services/field_service.py
def get(self, field_id: int, owner_id: int) -> FieldRecord:
    return require_found(self.fields.get_owned(field_id, owner_id))
```

```sql
-- Direct ownership (fields)
SELECT ... FROM fields WHERE id = %s AND user_id = %s;
SELECT ... FROM fields WHERE user_id = %s ORDER BY id;           -- lists
UPDATE fields SET name = %s WHERE id = %s AND user_id = %s RETURNING ...;
-- Nested ownership: the child must belong to the path's parent and to the user
SELECT p.* FROM plantings p JOIN fields f ON f.id = p.field_id
 WHERE p.id = %s AND p.field_id = %s AND f.user_id = %s;
-- Two levels (irrigation_logs → plantings → fields)
SELECT l.* FROM irrigation_logs l
  JOIN plantings p ON p.id = l.planting_id JOIN fields f ON f.id = p.field_id
 WHERE l.id = %s AND l.planting_id = %s AND p.field_id = %s AND f.user_id = %s;
```

**Collections** return `Page[T]` (`{"items": [...], "next_cursor": ...}`) ordered by
`id ASC`. Add `page: Annotated[PageRequest, Depends(page_params("<resource>"))]` to the
route, query `WHERE id > %s ... ORDER BY id LIMIT limit + 1` (plus the owner filter), and
return `encode_cursor("<resource>", last_id)` when the extra row exists (see
`services/crop_service.py`). `limit` is 1–100 (default 20). Malformed cursors and cursors
from another list return `422 VALIDATION_ERROR`; a list with filters must store them in
the cursor and compare them.

`tests/backend/test_protected_routes.py` (test-only owned resource over HTTP) and
`tests/backend/test_ownership_sql.py` (these queries on the real schema) show the pattern.

### Running the backend

Run all required services with one command (Docker required). The Compose project
name is fixed to `dalasu`, so Docker Desktop groups `db`, `migrate`, and `api`
together. `migrate` exits successfully after applying migrations; this is expected.

```bash
docker compose up -d --build
curl http://localhost:8000/health/live
curl http://localhost:8000/health/ready
```

Swagger UI: <http://localhost:8000/docs>; OpenAPI: <http://localhost:8000/openapi.json>.
`/health/live` checks the process; `/health/ready` checks database access and the
presence of the `users` table (503 if unavailable). These operational endpoints
are public and outside `/api/v1`. They do not validate the complete schema.
Business routes from the v1 contract are not yet implemented.

Compose binds ports 8000 and 5432 to localhost. If occupied, set `DALASU_API_PORT`
and `DALASU_DB_PORT` in `.env` (copy `.env.example` first), and use those ports in
URLs. For host Python, also update the port in `DALASU_DATABASE_URL`.
Its fixed credentials are for
local development only. PostgreSQL data persists in `postgres_data`.
Migrations are versioned in `db/alembic/versions`; applied revisions are tracked in
`alembic_version`. Keep `db/migrations/001_initial_schema.sql` immutable because
revision `0001` uses it. Add future changes as new revisions.

```bash
docker compose run --rm migrate alembic current
docker compose run --rm migrate alembic upgrade head
```

For a database previously initialized by the SQL entrypoint, first back it up and
verify that its schema matches `001_initial_schema.sql` exactly. Then run
`docker compose run --rm migrate alembic stamp 0001` once to record that baseline
without recreating tables, then run `alembic upgrade head` to apply later revisions.
Never stamp an empty or mismatched database.

For host development, use `alembic revision -m "describe change"` and implement
`upgrade()` / `downgrade()` explicitly, or use `--autogenerate` against the model
registry metadata and review the generated revision manually.
`alembic downgrade base` drops all application tables and their data; use it only
on a disposable test database. Do not delete the volume to apply schema changes.
Use `docker compose down` to stop services while retaining data.

For local Python development, start only the database and use the project venv:

```bash
docker compose up -d db
cp .env.example .env
python -m pip install -r requirements-backend-dev.txt
python -m pip install -e .
alembic upgrade head
python -m uvicorn backend.main:app --reload
python -m pytest tests/backend/ -q
```

Migration integration test and other database tests. **They are destructive** (they
include a downgrade): the URL must point to an empty, disposable database, never to the
development one. The Compose service `db-test` provides it on port 5434 and keeps its
data in memory.

PowerShell:

```powershell
docker compose --profile test up -d --wait db-test
$env:DALASU_TEST_DATABASE_URL = "postgresql://dalasu_test:dalasu_test@127.0.0.1:5434/dalasu_test"
python -m pytest tests/backend -q -rs
Remove-Item Env:DALASU_TEST_DATABASE_URL
docker compose --profile test rm -sf db-test
```

Bash:

```bash
docker compose --profile test up -d --wait db-test
DALASU_TEST_DATABASE_URL=postgresql://dalasu_test:dalasu_test@127.0.0.1:5434/dalasu_test python -m pytest tests/backend -q -rs
docker compose --profile test rm -sf db-test
```

If a run is interrupted and leaves tables behind, recreate the container: run the `rm`
command, then the `up` command again.

On PowerShell use `Copy-Item .env.example .env`. Environment variables override
`.env`. Configure `DALASU_DATABASE_URL`, `DALASU_DATABASE_TIMEOUT_SECONDS`,
`DALASU_CORS_ORIGINS` (JSON array, e.g. `["http://localhost:3000"]`) and the JWT
settings described in [Authentication](#authentication). CORS is
disabled for cross-origin browser clients unless origins are explicitly listed.
The Compose API uses its internal `db` hostname; the example URL is for host Python.
The backend has separate dependencies and does not load or train ML models on
startup. Install both dependency files to run the complete test suite.

Pool startup/shutdown follows FastAPI's
[lifespan mechanism](https://fastapi.tiangolo.com/advanced/events/) and
[Psycopg pool lifecycle](https://www.psycopg.org/psycopg3/docs/advanced/pool.html).

## Structure

```
data/              data provenance (README.md) and processed daily splits
models/            trained ML-only models (random_forest.joblib, xgboost.json)
reports/           generated metrics and comparison report
src/ml/data/       daily dataset builder
src/ml/evaluation/ metrics and FAO-56 vs ML comparison
src/ml/fao56/      FAO-56 Penman-Monteith ET0 and baseline
tests/             automated tests
docs/              pre-defense documents 01–11
docs/adr/          architecture decision records
diagrams/          PlantUML sources and rendered diagrams
requirements.txt   pinned dependencies
pyproject.toml     package metadata for an editable install
```

## Setup and tests

Run all commands from the repository root.

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-backend-dev.txt
pip install -e .
python -m pytest
```

bash / macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-backend-dev.txt
pip install -e .
python -m pytest
```

After `pip install -e .` the commands below are the same on every OS and need no
`PYTHONPATH`.

## Run FAO-56 baseline

```
python -m ml.fao56.baseline
```

The metrics are written to `reports/baseline_metrics.csv`. Decision D-1 (ET0
without a crop coefficient compared with measured actual ET) is described in
[ADR 0004](docs/adr/0004-compare-et0-with-observed-et.md).

## Train ML-only ET models

Reproduce the Random Forest and XGBoost training run with:

```
python -m ml.train_ml
```

The script directly predicts daily `et_obs_mm` from meteorological features. It uses
nested `TimeSeriesSplit` cross-validation without shuffling, tunes both models only on
`data/processed/train.csv` from 2015--2022, and saves models under `models/` and CV
reports under `reports/`. The held-out 2023--2024 test period is neither loaded nor
used during training. The script stops with an error if the training data extends past
2022-12-31.

`precip_mm` comes from the AmeriFlux BASE `P_PI_F_1_1_1` hourly amounts, summed
by day. The old FLUXNET `P_F` is not used because its 2015--2024 values were
filled entirely from the unsuitable `P_ERA` series. `ws_ms` is the original
mean FLUXNET `WS_F` measured at 6.2 m; conversion to 2 m belongs only to a
FAO-56 ET0 calculation, not to this ML-only training pipeline. See
[`data/README.md`](data/README.md) for provenance and rebuild instructions.

## Compare FAO-56, ML-only and hybrid models (phase 3)

Reproduce the final seven-model comparison on the 561 canonical holdout dates
from saved predictions, without inference, retraining or hyperparameter tuning:

```
PYTHONPATH=src python -m ml.evaluation.compare_models --from-files --phase3
```

The phase-3 check requires exactly FAO-56, RF/XGBoost ML-only, RF/XGBoost
Hybrid v0 and RF/XGBoost Hybrid + NDVI. It validates every date and observation
against `data/processed/test.csv` (absolute observation tolerance 1e-6 mm/day).
Missing models, changed dates/observations and non-finite values fail explicitly.

**Metric naming:** the final CSV uses `pearson_r2` for squared Pearson
correlation and `r2_score` for the coefficient of determination. `r2_score`
equals `nse` for these paired, single-output observations. Historical CV and
training artifacts retain `r2` = squared Pearson correlation; the Python
`r2()` function is a compatibility alias for `pearson_r2()`, not R².
Downstream readers of the final CSV must use `pearson_r2` instead of its former
`r2` column. Definitions, undefined-value policies and winners by metric are
included in `reports/fao56_ml_comparison.md`.

**Predictions contract.** Every model writes
`reports/predictions_<model>.csv` with columns `date,y_obs,y_pred`: ISO dates
(`YYYY-MM-DD`), observed `et_obs_mm` and the prediction in mm/day, one row per
valid test day (561 rows for 2023–2024). The built-in files are
`predictions_fao56_et0.csv`, `predictions_random_forest.csv` and
`predictions_xgboost.csv`; create only them with
`python -m ml.evaluation.predictions`. A new model, such as the hybrid, adds its
own `predictions_<model>.csv` to `reports/` and is picked up automatically.

`compare_models` first regenerates the three built-in files, then reads every
`reports/predictions_*.csv`, stops with an error unless all files have the same
dates and `y_obs`, and computes RMSE, MAE, Pearson r², R², bias, NSE and KGE per model.

- `--retrain` retrains both ML-only models first (about 18 minutes) and then
  regenerates their prediction files. XGBoost retraining has an observed MAE
  tolerance of ±0.003 mm/day; Random Forest matches at the reported precision.
- `--from-files` skips regeneration and only reads the existing files.

This writes `reports/comparison_metrics.csv` and
`reports/fao56_ml_comparison.md`. The report documents decision D-1 and uses
measured actual ET as the common target.

## Contributing

- Branches: `DAL-<n>-<short-name>`
- Commits: `DAL-<n>: <description>`
- Pull requests reference the task ID, describe how the change was checked, and are reviewed by the other team member.
- No secrets or personal data in the repository.

## DAL-31: Hybrid + NDVI

The residual RF and XGBoost use the original eight features plus `ndvi_last`
and `ndvi_age_days`. ET0 computation and the DAL-28 training procedure are
unchanged: 2015–2022 training, nested chronological CV (5 outer / 4 inner
folds), 16 randomized candidates, seed 42, selection by MAE. The 561 held-out
2023–2024 dates are read after both models have been fitted. NDVI is joined
backward only by DAL-30; provenance columns are not predictors.

Thirteen initial training rows have missing NDVI. A median imputer is fitted
inside each search fold, then saved with the final estimator. No rows are
removed and no test statistics are used. Weather and target values must match
the canonical data exactly. ET0 is not an additional feature in this experiment.

From the repository root, using the environment with `requirements.txt` installed:

```bash
python src/ml/data/build_ndvi.py
PYTHONPATH=src python -m ml.train_hybrid --use-ndvi
# Re-export existing v0 models to the common predictions contract:
PYTHONPATH=src python -m ml.evaluation.export_hybrid
PYTHONPATH=src python -m ml.evaluation.compare_models
python -m pytest -q
```

Models and preprocessing are stored together in `models/hybrid_ndvi/`.
The v0 artifacts remain in `models/`; old schema-v1 models remain loadable.
Schema-v2 metadata records feature order and serialization format. NDVI
pipelines use joblib for both estimators; only load trusted artifacts.
`reports/predictions_hybrid_ndvi_{rf,xgb}.csv` contain exactly
`date,y_obs,y_pred`, as required by DAL-25. Diagnostic components are separate
`components_hybrid_ndvi_*.csv` files. The v0 export now follows this same
contract. CV fold scores, selected parameters, aggregate scores and test
metrics use the `hybrid_ndvi_` prefix. Input hashes and library versions are
recorded in `models/hybrid_ndvi/hybrid_metadata.json`.

To regenerate NDVI predictions without training:

```bash
PYTHONPATH=src python -m ml.evaluation.export_hybrid \
  --models-dir models/hybrid_ndvi --test-path data/processed/ndvi/test.csv
PYTHONPATH=src python -m ml.evaluation.compare_models --from-files
```

### Repeat-training acceptance check

Run a second complete search and fit into separate directories:

```bash
PYTHONPATH=src python -m ml.train_hybrid --use-ndvi \
  --models-dir /tmp/dal31-repeat/models --reports-dir /tmp/dal31-repeat/reports
PYTHONPATH=src python -m ml.evaluation.check_reproducibility \
  reports /tmp/dal31-repeat/reports \
  --output reports/hybrid_ndvi_reproducibility.json
```

The acceptance tolerance is **absolute difference <= 1e-6 for each of MAE,
RMSE, bias, r², NSE and KGE**, separately for RF and XGBoost, with identical
input data, seed and dependency versions in the same environment. MAE, RMSE
and bias use mm/day; the other metrics are dimensionless. Dates and observed
values must match exactly. The checker recomputes metrics from full-precision
predictions, writes every difference and exits nonzero on failure. This is a
repeat-training check, not merely a reload of an existing estimator; it is
not a cross-platform guarantee. The older ML-only XGBoost tolerance is not
used for this experiment. Here r² is squared Pearson correlation, not sklearn
R²; NSE equals the latter for these complete observations.

See [DAL-31 results](reports/hybrid_ndvi_validation.md) for the measured NDVI
contribution and repeat-run evidence. Feature preparation, training, inference,
export and reproducibility checking are separate reusable components; future
feature groups should extend the explicit feature contract and validation,
without duplicating the training/CV loop.

### Measured result

На 561 общей тестовой дате US-Ne2 за 2023–2024 добавление ndvi_last и ndvi_age_days улучшило Hybrid относительно v0: MAE RF снизилась с 0,431587 до 0,414459 мм/день (на 3,97%), MAE XGBoost — с 0,412442 до 0,387753 мм/день (на 5,99%); RMSE снизилась соответственно с 0,624450 до 0,601038 и с 0,600067 до 0,556918 мм/день. При этом положительный bias вырос у обеих моделей, а KGE немного снизился, поэтому улучшение не охватывает все метрики. Hybrid + NDVI XGBoost также превзошёл сохранённый ML-only XGBoost по MAE и RMSE, тогда как RF остался немного хуже ML-only RF. Результат показывает полезный вклад двух NDVI-признаков в этом эксперименте с повторным подбором параметров, но не доказывает статистическую значимость или переносимость на другие станции и годы; настройки не выбирались по тестовым метрикам.

Two independent full runs passed all 12 metric checks; maximum absolute difference was 0 (tolerance 1e-6).

### Isolated ET0 feature experiments

Training and export share the same experiment identity. Optional ET0-feature
runs use `hybrid_with_et0` or `hybrid_ndvi_with_et0` in prediction/component
filenames and default to the corresponding subdirectory under `reports/`.
The exporter reads this mode from the saved model metadata, not the directory
name. For example:

```bash
PYTHONPATH=src python -m ml.evaluation.export_hybrid \
  --models-dir models/hybrid_with_et0
PYTHONPATH=src python -m ml.evaluation.export_hybrid \
  --models-dir models/hybrid_ndvi_with_et0
```

The second command automatically selects the NDVI test data. Explicit
`--test-path` and `--reports-dir` overrides remain available. Even when all
experiments are explicitly exported into the same reports directory, their
prediction names remain distinct, so an ET0-feature export does not replace
Hybrid v0 or Hybrid + NDVI predictions.

## Seasonal comparison (phase 4)

Run the seven-model analysis directly from saved predictions, without inference
or retraining:

```bash
PYTHONPATH=src python -m ml.evaluation.seasonal
```

The same canonical validation as phase 3 checks all 561 test dates and observed
values before grouping. DJF (Dec–Feb), MAM (Mar–May), JJA (Jun–Aug) and SON
(Sep–Nov) pool calendar months across 2023–2024; incomplete winters are retained.
This is calendar-season analysis, not crop-growth-stage analysis.

Outputs in `reports/`:

- `seasonal_dates.csv`: shared date-to-season audit (one row per test date).
- `seasonal_metrics.csv`: 28 model/season rows with sample counts, all phase-3
  metrics and explicit `undefined_metrics`; undefined numeric values use `NaN`.
- `seasonal_deltas.csv`: 16 hybrid/season rows; ΔMAE and ΔRMSE are hybrid minus
  matching ML-only (RF vs RF, XGBoost vs XGBoost), so negative means improvement.
- `seasonal_errors.svg`: standalone numeric heatmaps of MAE and RMSE, generated
  without extra dependencies; each panel has its own colour scale.
- `seasonal_comparison.md`: complete tables, lowest/highest-MAE seasons per
  model, hybrid findings and limitations. Undefined metrics appear as N/A.

Optional `--predictions-dir`, `--test-path` and `--output-dir` support isolated
reproduction; the fixed seven-model/561-date validation remains enabled.
Tests check month boundaries, leap days, identical samples, undefined groups,
hand-computed deltas, weighted recovery of overall errors and byte-stable outputs.

## Crop-stage evidence and NDVI proxies

```bash
PYTHONPATH=src python -m ml.data.build_phenology
```

See [phenology method and source audit](docs/14-phenology-labels.md). The builder
uses the DAL-29 raw NDVI export and DAL-30 scene-selection rules. Unique usable
2015–2022 snapshots determine fixed percentile thresholds; test ET, predictions
and model errors are not used. Policy, source registry, annual crop context and
an intentionally empty observed-interval template live in
`data/metadata/phenology/`.

Outputs in `data/processed/phenology/` include all 731 calendar labels, the 561
canonical test labels, non-overlapping intervals, fitted policy/provenance and
coverage reports. Every label carries observed/approximate/unknown status and
separate actual-stage and NDVI-proxy fields. Missing/stale/ambiguous NDVI is
explicitly unknown, not filled from future scenes.

**Evidence limit:** no verified 2023–2024 field-stage intervals were obtained.
All actual stages remain unknown; 2023 maize/2024 soybean are annual rotation
inferences, not day-specific observations. Low NDVI is not verified off-season.
Proxy labels may support descriptive vegetation-phase analysis, but do not
complete an analysis by actual agronomic stage. Registered field records can be
added later using the validated observed-interval contract.

## Evaluation by frozen NDVI vegetation proxies

```bash
PYTHONPATH=src python -m ml.evaluation.phenology
```

Reads the seven saved prediction files and `data/processed/phenology/test_labels.csv`;
no training, inference or stage-boundary adjustment. Produces
[the report](reports/phenology_comparison.md), [SVG chart](reports/phenology_errors.svg),
and `reports/phenology_{metrics,deltas,coverage,dates,joined,context}.csv` plus an
input/code hash manifest. Results include pooled 2023–2024 and each year separately,
crop provenance, unknown coverage, sample counts, small-group flags (`n < 30`),
and explicit undefined metrics. NDVI groups are approximate vegetation phases;
low greenness does not establish actual off-season. Missing or unequal date sets
fail validation instead of silently reducing the cohort.

```bash
PYTHONPATH=src python -m pytest tests/test_phenology_evaluation.py -q
```

## Phase 4: RF versus XGBoost residual correction

```bash
PYTHONPATH=src python -m ml.evaluation.phase4
```

Creates [the phase-4 synthesis](reports/phase4_summary.md), full-precision
`phase4_metrics.csv`, `phase4_deltas.csv`, `phase4_stability.csv`, coverage/date
audits, three SVGs (pooled and individual years), and an input/code hash manifest.
Compares RF versus XGBoost within v0 and NDVI feature sets, and NDVI versus v0
within each algorithm. Saved metadata contracts and common observed dates are
validated; no training, inference, or label adjustment is performed. All metrics
are recalculated from prediction files rather than rounded report tables.
Bias magnitude and KGE components expose tradeoffs hidden by MAE/RMSE alone.

**Accepted scope (2026-11-03):** the user chose the existing frozen NDVI phases.
Objective 4 is now “Seasonal and NDVI-derived vegetation-phase analysis”; Objective
5 remains “Random Forest vs XGBoost as residual-correction component”. This is an
explicit refinement of the original growth-stage objective, not a claim that
satellite proxies are field-observed agronomic stages.

The agreed phase 4 is complete: seasonal comparison, seven-model evaluation by
NDVI proxies (`phenology_comparison.md`), and RF/XGBoost residual-correction
comparison. Of 561 test dates, 351 (62.57%) have one of four proxy labels; 210
(37.43%) remain unknown and are evaluated separately. Labels, thresholds and
models were not changed to improve test results. Small groups and per-year
coverage remain explicit. `phase4_readiness.json` separates completion of this
scope from actual-stage evidence, which remains unavailable (0/561 days).

```bash
PYTHONPATH=src python -m ml.evaluation.seasonal
PYTHONPATH=src python -m ml.evaluation.phenology
PYTHONPATH=src python -m ml.evaluation.phase4
```

Field-stage support is retained as an optional future extension. Its diagnostic
CSV is separate from the main proxy report. `--require-complete-stages` is an
optional check for that extension and still exits 2 without full field evidence;
it is **not** the acceptance command for the agreed NDVI scope. Daily observed
labels, if supplied, must match registered field intervals and provenance.
See [optional field-data retrieval](docs/15-phase4-field-data.md).
Results apply only to US-Ne2, 2023–2024, without statistical-significance claims.

```bash
PYTHONPATH=src python -m pytest tests/test_phase4.py tests/test_phenology_evaluation.py -q
```
