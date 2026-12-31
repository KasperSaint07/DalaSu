# Database schema

Status: initial application schema designed for PostgreSQL; backend integration and
persistence-after-restart acceptance (FR-09) remain separate implementation work.
Scientific datasets and trained models remain in their existing files (ADR 0002).

## Artifacts and installation

- [Executable initial migration](../db/migrations/001_initial_schema.sql) plus later
  numbered migrations (e.g. [002](../db/migrations/002_users_is_active.sql), which adds
  `users.is_active`, [003](../db/migrations/003_seed_crops.sql), which seeds the
  [crop catalog](18-crop-catalog.md), and
  [004](../db/migrations/004_plantings_balance_start_date.sql), which adds
  `plantings.balance_start_date`) are the authoritative column/type/nullability/constraint definition.
- [ER diagram (SVG)](../diagrams/database.svg) and
  [editable PlantUML source](../diagrams/database.puml) show the main attributes.
  Shared `created_at` columns are omitted from the diagram for readability.

Apply once to an **empty application database**, using a migration-owner role:

```bash
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f db/migrations/001_initial_schema.sql
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f db/migrations/002_users_is_active.sql
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f db/migrations/003_seed_crops.sql
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f db/migrations/004_plantings_balance_start_date.sql
```

Each migration is transactional; 001 creates exactly eight tables, and requires no
PostGIS or other extension. Do not rerun it against an initialized database.
Future changes require numbered migrations; there is deliberately no destructive
reset script. Application roles must not own the schema.

## Entities and relationships

| Table | One row represents | Relations |
|---|---|---|
| `users` | Account with normalized unique email and password hash | Owns many fields |
| `fields` | Whole field, area and representative weather coordinate | Belongs to one user; has soil versions, planting seasons and weather |
| `crops` | Versioned crop parameter set with localized names | Shared by many plantings |
| `soil` | Versioned effective root-zone soil estimate for one field | Many estimates per field; each planting selects one |
| `plantings` | One whole-field crop season and initial balance | Selects a crop and soil record; has recommendations and irrigation events |
| `weather_daily` | A provider's daily observation or forecast revision | Belongs to a field; can support many recommendations |
| `recommendations` | One computed target day from one model run | References planting and exact weather revision |
| `irrigation_logs` | One actual irrigation event | Belongs to a planting; optionally references its recommendation |

Identity primary keys are `bigint`. Foreign keys use `RESTRICT` to prevent
accidental deletion of historical data. Archive fields with `archived_at`;
account erasure requires a separately designed retention/anonymization process.

## Units and agronomic meaning

- `area_ha`: hectares; latitude/longitude: WGS84 degrees; elevation and root/soil
  depth: metres. Coordinates represent a point, not a polygon.
- Weather: Celsius, relative humidity in %, wind measured/normalized to 2 m in
  m/s, daily solar radiation in MJ/m²/day, daily precipitation and ET₀ in mm.
  `et0_mm` is the provider's value, optional, and used only for comparison. Missing mandatory weather
  values must be resolved or rejected during ingestion, never filled with zero.
- Soil field capacity and wilting point are volumetric fractions (m³/m³), with
  `0 <= wilting_point < field_capacity <= 1`. Root depth must not exceed the
  represented soil depth without an explicit estimation policy.
- Crop coefficients use initial, midseason and end values. Four stage durations
  define initial, development, midseason and late stages; development interpolates
  initial→mid, late interpolates mid→end. No arbitrary fourth constant is needed.
- `initial_depletion_mm` is required input, not an implicit assumption of wet soil. It is the
  deficit at the start of `balance_start_date`, which is on or after `planted_on`.
  TAW = 1000 × (field_capacity − wilting_point) × root_depth_m. RAW = TAW × the depletion
  fraction adjusted for each day's ETc ([rules](19-fao56-calculation-rules.md#5-soil-water-taw-p-and-raw)).
  The service checks initial depletion against TAW.
- Recommendation `irrigation_mm` and log `applied_mm` are **gross applied depths**.
  Effective irrigation = applied_mm × event efficiency. Use actual event efficiency
  for the balance; planting efficiency is the planning default. A zero-depth
  recommendation means no irrigation; actual logs must have a positive depth.
  Volume in m³ = depth_mm × area_ha × 10; do not store a second editable volume.
- `depletion_mm` is predicted root-zone depletion on the target day, after rain and logged
  irrigation, and before the suggested irrigation and that day's ETc. `etc_mm` and effective precipitation describe that same day.
  The calculation convention and initial state belong in `input_snapshot`.

## History, uniqueness and consistency

A planting is open while `ended_on IS NULL`; a partial unique index allows only
one open planting per field. The MVP assumes one crop covers the entire field.
Closed historical intervals must also be checked for overlaps by the service
under a field-row lock; the partial index alone does not enforce this rule.
End dates are inclusive. Mixed cropping needs a future field-zone model.

Soil and crop parameter records used by a planting should be immutable. Create
new records for corrected versions; crop `code` identifies the parameter version
(e.g. `maize:v1`). New plantings select the appropriate records. Service permissions
and write paths must enforce this immutability; this initial DDL does not add
update-denial triggers.

Weather uniqueness is `(field_id, weather_date, source, kind, issued_at)`.
`issued_at` is the provider's revision timestamp; if unavailable, the importer
must assign a stable revision identifier timestamp and reuse it on retries.
`fetched_at` is ingestion time. Open-Meteo returns no revision time, so its rows use the fetch
time for both, shared by all rows of one fetch. Forecast and observed data can coexist for the
same date. Choose a source/kind explicitly, then the latest eligible issue;
never use a later-issued forecast when reproducing an earlier calculation.

Recommendations are append-only calculation results. One seven-day calculation
writes seven rows in a transaction with the same `generated_at` and model version.
Select the latest result per planting/target date by `generated_at DESC, id DESC`.
No uniqueness on planting/date prevents historical runs from being overwritten.
`input_snapshot` records the complete resolved inputs: soil/crop values, weather
history and revision IDs, initial balance, incorporated irrigation event IDs and
values, NDVI value/date or absence, efficiency, model/configuration versions and
calculation conventions. The database checks only that this is a JSON object;
the service must validate its structure and completeness. `method` records the
actual method used and `fallback_reason` explains missing/stale NDVI when relevant.

Composite foreign keys ensure a planting uses soil from its own field, a
recommendation uses weather for its field and target date, and an irrigation log
cannot claim a recommendation from another planting. Multiple actual events may
fulfil one recommendation. Actual logs, not recommendation amounts, feed the
next balance calculation (FR-10).

## Service responsibilities and access

The schema is not an authorization layer. Every read/write must scope ownership
through `fields.user_id`; clients cannot supply another user's field/planting ID
without an ownership check. Use parameterized queries and securely hashed
passwords; never store plaintext passwords. Row-level security,
email verification and shared advisor access are future integration work.

Validate IANA time zones, provider payloads, non-finite numeric inputs, planting
interval overlaps, irrigation dates within the season, and recommendation dates
within the requested seven local calendar days and planting interval at calculation
time. Later season closure may leave retained forecasts beyond the actual end
date; these remain historical records, not valid irrigation advice (see the
[API contract](17-api-contract.md#seven-day-recommendations)). Only actual irrigation
events beyond the proposed end date block closure. Group
`timestamptz` irrigation events by the field's time zone, not the server's zone.
Do not change ownership/location/area/timezone on historical fields without a
versioning policy. Changes to irrigation balance inputs mark prior recommendations
stale while preserving their snapshots. For open seasons, the next calculation
uses the corrected journal for today's seven-day window; closed-season and past
results remain historical without recalculation in API v1. API retry/idempotency behavior also
needs implementation; identity IDs alone do not deduplicate irrigation submissions.

Indexes support owner field lists, planting history/open season, date-ordered
weather, recommendations, irrigation history and foreign-key lookups. Measure
actual queries before adding partitioning or more indexes. Daily satellite time
series, notification delivery and audit logs are outside these eight entities;
JSON snapshots are not a replacement for a future NDVI history table (FR-12).

## Planned changes (DAL-57, NOT implemented yet)

**Nothing in this section exists in the migrations, models or diagram.** The
[API contract](17-api-contract.md) and [calculation rules](19-fao56-calculation-rules.md) need these
changes before the related endpoints can be built.

| Table | Planned change | Reason |
|---|---|---|
| `crops` | `height_m numeric(5,3) NOT NULL`, from 0.1 to 10; one-time backfill ([values](18-crop-catalog.md#planned-crop-height-not-implemented-yet)) | Kc climate adjustment |
| `plantings` | `journal_revision integer NOT NULL DEFAULT 0` | Stale recommendations |
| `weather_daily` | `humidity_min_pct`, `humidity_max_pct numeric(5,2)`, nullable, 0–100, min ≤ max | Vapour pressure and Kc |
| `weather_daily` | `provider_elevation_m numeric(8,2)`, nullable | Fields without elevation |
| `weather_daily` | `kind` also allows `analysis` | Past model data is not an observation |
| `recommendations` | `et0_mm numeric(8,3)`, `kc numeric(5,3)`, `ks numeric(4,3)`, `raw_mm numeric(9,3)` | Explain the result |
| `recommendations` | `day_offset smallint` 0–6, `assumed_prior_irrigation_mm numeric(9,3)` | Separate today's advice from planned days |
| `recommendations` | `warnings jsonb NOT NULL DEFAULT '[]'` (array), `journal_revision integer` | Warnings; stale check |
| `irrigation_logs` | `updated_at timestamptz NOT NULL` | Journal corrections |

The new `recommendations` columns are required for new rows. The table is empty until calculation is
implemented, so they need no backfill.

New table `idempotency_keys` ([behavior](17-api-contract.md#retry-behavior-and-errors)):

| Column | Type | Rule |
|---|---|---|
| `id` | bigint identity | Primary key |
| `user_id` | bigint | References `users(id)` |
| `method` | text | `POST` or `PATCH` |
| `path` | text | Full path with IDs |
| `idempotency_key` | uuid | Unique together with `user_id`, `method`, `path` |
| `body_sha256` | text | 64 lowercase hex characters |
| `status` | text | `in_progress` or `completed` |
| `lock_token`, `locked_until` | uuid, timestamptz | Required while `in_progress` |
| `response_status`, `response_body`, `response_location` | integer, jsonb, text | Status and body are required when `completed`; location is nullable |
| `created_at`, `completed_at`, `expires_at` | timestamptz | `expires_at` = `completed_at` + 24 hours; index for cleanup |

An expired row is treated as absent. A periodic cleanup deletes expired rows.

## Verification

Render/check the diagram with:

```bash
plantuml -charset UTF-8 -checkonly diagrams/database.puml
plantuml -charset UTF-8 -tsvg diagrams/database.puml
```

Validated on 2026-12-01 against PostgreSQL 17.12 in the local
`dalasu-postgres` Docker container, using the initially empty `dalasu` database:

- The migration committed successfully and created all eight tables.
- Valid inserts across all tables, two weather revisions for the same day, and
  irrigation events with and without a recommendation succeeded.
- Fifteen invalid writes were rejected with the expected SQLSTATE: unnormalized
  and duplicate email, nonpositive area, invalid soil water bounds, cross-field
  soil, duplicate open planting, invalid season end, mismatched recommendation
  field/date, non-object snapshot, cross-planting irrigation recommendation,
  zero applied irrigation, invalid efficiency, duplicate weather revision and
  deletion of an owner with dependent fields.
- Fixture inserts were rolled back and their absence was verified.
- A separately committed field was read with its original name, area and
  coordinates after restarting the container. Its temporary field and owner
  records were then deleted.

These checks establish database-level behavior and restart persistence. They do
not complete FR-09 end to end: saving/restoring crop and planting information
through the future application, authorization, and service-level rules still
require integration tests. Rerun database checks when migrations change.
