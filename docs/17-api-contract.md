# DalaSu API contract v1

Status: implementation contract, 2026-12-01. **Implemented:** `POST /auth/register`,
`POST /auth/login`, `GET /users/me`, `PATCH /users/me` (DAL-49, DAL-50),
`GET /crops` (DAL-52), and creating and reading fields, soil and plantings (DAL-60).
Both PATCH endpoints for fields and plantings and all other
endpoints are **not implemented yet**. This document defines the first FastAPI/Flutter integration against
the [application schema](16-database-schema.md) and [requirements](06-requirements.md).
Examples are synthetic fixtures, not measured weather or validated recommendations.
The existing offline ML pipeline is not an HTTP service.

Updated 2026-12-31 (DAL-57): weather refresh, `current_local_date`, old seasons, FAO-56 and
`auto`, and idempotency. Formulas, rounding and worked numbers are in
[FAO-56 calculation rules](19-fao56-calculation-rules.md). Fields that need a migration are listed in
[planned schema changes](16-database-schema.md#planned-changes-dal-57-not-implemented-yet).

**Scope of v1.** Production calculations use FAO-56 only; the ML models stay a research comparison
on US-Ne2. The Web client offers the same v1 workflow as Android. This scope is the team's proposal
to the supervisor; this document does not record a confirmation.

## Conventions

- Base path: `/api/v1`. Production transport: HTTPS. Bodies and responses use
  `application/json`; GET requests have no body. PATCH uses a partial JSON object.
- IDs are positive PostgreSQL bigint values serialized as **decimal strings**,
  including path parameters, to avoid precision loss in web clients. A malformed
  or out-of-range path ID (not `^[1-9][0-9]{0,18}$` within bigint) returns `422
  VALIDATION_ERROR` after authentication, without checking whether a resource exists.
- Dates are `YYYY-MM-DD` in the field's IANA time zone. Timestamps are RFC 3339
  with an explicit offset; responses normalize timestamps to UTC (`Z`). Examples
  use `Asia/Almaty`. The server's time zone never determines a field's calendar day.
- `current_local_date` is a read-only date: today in the field's time zone, computed by the
  server for each response. Field, Planting and both recommendation responses include it. The
  client uses it for "today" and never uses the device clock.
- Numeric measurements are JSON numbers, finite and within the database bounds.
  Depths are mm, area ha, volume m³, elevations/depths m, coordinates WGS84 degrees.
  Gross irrigation volume = depth_mm × area_ha × 10. Volume is read-only.
  Calculated values are rounded half-up to three decimals
  ([rounding rules](19-fao56-calculation-rules.md#9-rounding-and-tolerances)).
- Object responses contain the documented fields, including nullable fields.
  Unknown request properties are rejected with `422`. Clients tolerate additional
  response properties. Breaking changes require a new API version.
- All inputs listed in examples are required unless explicitly marked optional.
  Server-generated IDs, ownership, timestamps and computed quantities are read-only.
- Collection responses use `{"items": [...], "next_cursor": null}`. For fields,
  crops, soil, plantings and irrigation logs, `limit` defaults to 20 (1–100), and
  `cursor` is optional and opaque. Order is `id ASC`; a cursor binds the filters
  and last ID. Invalid or mismatched cursors return `422`. Empty lists return `200`.
  Weather and recommendation windows are bounded and unpaginated.
- `Accept-Language: ru` or `kk` selects recommendation explanation language;
  otherwise use the account language. Other values return `422`. Machine codes,
  property names and units are language-independent. Crop responses include both names.

## Authentication and ownership

Register and login are public. Every other endpoint requires
`Authorization: Bearer <access_token>`. Missing, expired or invalid credentials
return `401` with `WWW-Authenticate: Bearer`. Access tokens expire after 3600 seconds;
v1 has no refresh endpoint. The client logs in again after expiry and removes its
local token on logout. Immediate token revocation is outside this contract.

Scope every field and nested resource query to the authenticated owner. A missing
resource and another user's resource both return `404`; never expose ownership
through error details. Verify nested IDs belong to the path's field/planting.
Clients cannot choose `user_id` or submit password hashes. Crop definitions are
shared read-only reference data. Provider ingestion is internal, not a public write API.

## Endpoint index

Paths below are relative to `/api/v1`. The success shape names refer to the full
JSON examples in the following sections; list items use exactly those shapes.

| Method | Path | Success | Purpose |
|---|---|---|---|
| POST | `/auth/register` | 201 User | Create an account |
| POST | `/auth/login` | 200 Token | Obtain access token |
| GET | `/users/me` | 200 User | Current account |
| PATCH | `/users/me` | 200 User | Update name/language |
| GET | `/crops` | 200 Crop list | Versioned crop parameters |
| GET | `/fields` | 200 Field list | Owner's fields |
| POST | `/fields` | 201 Field | Register a field |
| GET | `/fields/{field_id}` | 200 Field | Read a field |
| PATCH | `/fields/{field_id}` | 200 Field | Rename/archive a field |
| GET | `/fields/{field_id}/soil` | 200 Soil list | Soil versions |
| POST | `/fields/{field_id}/soil` | 201 Soil | Add a soil version |
| GET | `/fields/{field_id}/plantings` | 200 Planting list | Season history |
| POST | `/fields/{field_id}/plantings` | 201 Planting | Start a season |
| GET | `/fields/{field_id}/plantings/{planting_id}` | 200 Planting | Read a season |
| PATCH | `/fields/{field_id}/plantings/{planting_id}` | 200 Planting | Close a season |
| GET | `/fields/{field_id}/weather` | 200 Weather list | Available daily weather |
| POST | `/fields/{field_id}/plantings/{planting_id}/recommendations` | 201 Recommendation window | Calculate seven days |
| GET | `/fields/{field_id}/plantings/{planting_id}/recommendations` | 200 Recommendation list | Read latest results |
| GET | `/fields/{field_id}/plantings/{planting_id}/irrigations` | 200 Irrigation list | Actual irrigation journal |
| POST | `/fields/{field_id}/plantings/{planting_id}/irrigations` | 201 Irrigation | Record actual irrigation |
| PATCH | `/fields/{field_id}/plantings/{planting_id}/irrigations/{irrigation_id}` | 200 Irrigation | Correct an event |

No hard-delete endpoints are exposed. Archive fields and close seasons to preserve
history. Notifications (FR-11), NDVI season charts (FR-12), advisor sharing, email
verification and password recovery need separate contracts and implementation.

## Accounts

`POST /auth/register` request:

```json
{"email":"farmer@example.com","password":"demo-only-password","display_name":"Алия","language_code":"ru"}
```

`201` response (User), also returned by `GET /users/me`:

```json
{"id":"1","email":"farmer@example.com","display_name":"Алия","language_code":"ru","created_at":"2026-04-01T08:00:00Z"}
```

Trim and lowercase email before validation/storage; require a valid email address.
Password length is 12–128 characters, without trimming or truncation. Never return
or log passwords/hashes. `display_name` is trimmed, nonempty and at most 100
characters after trimming. `language_code`
is optional at registration (default `ru`), and must be `ru` or `kk`.
Duplicate normalized email returns `409 EMAIL_EXISTS`.

`POST /auth/login` request and `200` response (Token):

```json
{"email":"farmer@example.com","password":"demo-only-password"}
```

```json
{"access_token":"<opaque-access-token>","token_type":"bearer","expires_in":3600}
```

Unknown email and wrong password both return `401 INVALID_CREDENTIALS`.
`PATCH /users/me` accepts one or both of `display_name`, `language_code`, neither
nullable, with the same rules as registration. Omitted properties are unchanged.
Example request: `{"language_code":"kk"}`. Response is User above with
`language_code: "kk"`. An empty object, `null`, an invalid value, or any other
property (`email`, `password`, `id`, ...) returns `422 VALIDATION_ERROR` and changes
nothing. Email/password changes are outside v1.

## Fields and crop catalog

`POST /fields` request:

```json
{"name":"Северное поле","area_ha":12,"latitude":43.25,"longitude":76.95,"elevation_m":800,"timezone":"Asia/Almaty"}
```

`201` response (Field), also returned by `GET /fields/10`:

```json
{"id":"10","name":"Северное поле","area_ha":12,"latitude":43.25,"longitude":76.95,"elevation_m":800,"timezone":"Asia/Almaty","current_local_date":"2026-06-01","archived_at":null,"created_at":"2026-04-01T08:10:00Z"}
```

`name` is trimmed/nonempty, `area_ha > 0`, latitude −90…90, longitude −180…180.
`elevation_m` is optional/nullable (default null; calculations then use the weather provider's
elevation); `timezone` is optional (default
`Asia/Almaty`) and must be a valid IANA identifier. Reject null for other inputs.
`POST /fields` returns `Location: /api/v1/fields/10`.

`GET /fields?archived=false&limit=20` returns
`{"items":[<Field above>],"next_cursor":null}`. `archived` is an optional boolean,
default false; true lists only archived fields.

`PATCH /fields/10` accepts `name` and/or `archived` (boolean). Request
`{"name":"Поле № 1"}` returns Field with the new name. Request `{"archived":true}`
returns Field with `archived_at: "2026-09-30T10:00:00Z"` (server time).
Repeating the same archive state preserves its timestamp; false clears it.
Reject archive while a season is open with `409 OPEN_PLANTING`.
Area, location and time zone are immutable in v1; register a new field to change
them. Archived fields remain readable but reject nested writes with
`409 FIELD_ARCHIVED`; restore the field before writing.

`GET /crops?limit=20` returns a Crop list:

```json
{"items":[{"id":"2","code":"maize:demo-v1","name_ru":"Кукуруза","name_kk":"Жүгері","kc_initial":0.3,"kc_mid":1.2,"kc_end":0.35,"initial_days":20,"development_days":30,"mid_days":40,"late_days":30,"root_depth_m":1,"height_m":2,"depletion_fraction":0.5,"source":"synthetic contract fixture","version":"demo-v1","created_at":"2026-04-01T07:00:00Z"}],"next_cursor":null}
```

The example is synthetic. `height_m` is planned (needed for the Kc climate adjustment); the
implemented `GET /crops` does not return it yet. The seeded catalog (`fao56-kz-v1`, 7 crops from FAO-56) and its
selection rules are in [18-crop-catalog.md](18-crop-catalog.md).

Crop IDs select immutable parameter versions. Kc interpolates across development
and late stages; this is not a catalog of four unrelated constants.

## Soil versions

`POST /fields/10/soil` request:

```json
{"texture":"loam","field_capacity":0.3,"wilting_point":0.15,"depth_m":1.2,"source":"manual","sampled_on":"2026-04-01"}
```

`201` response (Soil):

```json
{"id":"20","field_id":"10","texture":"loam","field_capacity":0.3,"wilting_point":0.15,"depth_m":1.2,"source":"manual","sampled_on":"2026-04-01","created_at":"2026-04-01T08:15:00Z"}
```

`GET /fields/10/soil?limit=20` returns
`{"items":[<Soil above>],"next_cursor":null}`. `sampled_on` is optional/nullable
(default null). Texture/source are nonempty text. Require
`0 <= wilting_point < field_capacity <= 1` and `depth_m > 0`. Water content is a
volumetric fraction, not a percentage. Corrections create new versions; no PATCH.

## Planting seasons

`POST /fields/10/plantings` request:

```json
{"crop_id":"2","soil_id":"20","planted_on":"2026-04-15","balance_start_date":"2026-06-01","initial_depletion_mm":60,"irrigation_efficiency":0.8}
```

`201` response (Planting), also returned by `GET /fields/10/plantings/30`:

```json
{"id":"30","field_id":"10","crop_id":"2","soil_id":"20","planted_on":"2026-04-15","balance_start_date":"2026-06-01","ended_on":null,"initial_depletion_mm":60,"irrigation_efficiency":0.8,"current_local_date":"2026-06-01","created_at":"2026-06-01T02:30:00Z"}
```

`GET /fields/10/plantings?status=open&limit=20` returns
`{"items":[<Planting above>],"next_cursor":null}`. Optional `status` is
`all` (default), `open`, or `closed`.

`irrigation_efficiency` is optional (default 1), with `0 < value <= 1`.
`initial_depletion_mm` is required: never assume initially wet soil. Require
`0 <= initial_depletion_mm <= TAW`, where
`TAW = 1000 × (field_capacity − wilting_point) × root_depth_m` (150 mm here).
Root depth is constant for the season in v1.
Crop root depth must be no greater than soil depth. Soil must belong to this field.
An inaccessible soil/crop reference returns `404 RESOURCE_NOT_FOUND`.

### Starting the water balance

`balance_start_date` is the first day of the water balance. It is optional (default `planted_on`)
and must satisfy `planted_on <= balance_start_date <= current_local_date`; otherwise `422`.
`initial_depletion_mm` is the soil water deficit at the **start** of that day. Crop stages are still
counted from `planted_on`. Journal events before `balance_start_date` are stored, but do not affect
the balance.

This lets a farmer register a season that began weeks ago without entering every past irrigation.
The client asks for the date of the last **full** irrigation:

| Answer | `balance_start_date` | `initial_depletion_mm` |
|---|---|---|
| A past date | The next day | 0 |
| Today | Today | 0 |
| Before planting, or none | `planted_on` | The farmer's estimate |
| Does not know | Today | The farmer's estimate |

- *Today:* the next day would be in the future, so the balance starts today and that irrigation is
  already included in the 0. The client must not also add it to the journal: it would be counted
  twice and would hide today's crop water use.
- *A past date:* partial irrigations after the last full one must be added to the journal.
- *Estimate:* the client must ask for a value. It must never silently send 0.

One whole-field season may be open. Lock the field row and reject overlapping
inclusive planting intervals with `409 PLANTING_OVERLAP`; an existing open season
also conflicts. Crop, soil, `planted_on`, `balance_start_date` and initial depletion are immutable
after creation.

**Old seasons.** An open season stays calculable after its last crop stage: Kc end is held for 30
more days and rows carry the warning `crop_stages_ended`. After that, calculation returns
`409 SEASON_OVERDUE` and the client asks the farmer to close the season. Reading, journal changes
and closing still work. The [day-number rule](19-fao56-calculation-rules.md#31-day-number-and-stages)
gives the exact limit. There is no other age limit on `planted_on`.

`PATCH /fields/10/plantings/30` accepts only `ended_on`. Request
`{"ended_on":"2026-08-20"}` returns Planting with that end date. End date must be
on/after planting and no later than the field's current date. Reject closure if
actual irrigation events have a local date after the proposed end date
(`409 SEASON_HAS_LATER_RECORDS`). Forecast recommendations never block closure:
retain their rows and snapshots, including dates beyond the new end date, and
mark those rows `applicability: "outside_season"` when reading them. Serialize
closure, calculation and journal writes under the same field-row lock so these
checks use committed state. Closing is final in v1; repeating the same date
succeeds, while changing it/reopening returns `409 PLANTING_CLOSED`.

## Weather

`GET /fields/10/weather?from=2026-06-01&to=2026-06-01&kind=forecast&source=open-meteo&as_of=2026-06-01T03:00:00Z`
returns `200`:

```json
{"items":[{"id":"40","field_id":"10","weather_date":"2026-06-01","kind":"forecast","source":"open-meteo","issued_at":"2026-06-01T00:05:00Z","fetched_at":"2026-06-01T00:05:00Z","tmin_c":15,"tmax_c":28,"humidity_pct":45,"humidity_min_pct":26,"humidity_max_pct":64,"wind_2m_ms":2,"solar_radiation_mj_m2":22,"precipitation_mm":0,"et0_mm":5.6,"provider_elevation_m":834}],"next_cursor":null}
```

`from`, `to`, `kind` (`forecast`, `analysis` or `observed`) and `source` are required;
`as_of` is optional (default request time). Range is inclusive, 1–31 days.
Return the latest issue at/before `as_of` for each date in ascending date order;
never mix sources/kinds silently. Absent dates are omitted, not zero-filled.
Unsupported source returns `422`. Reads do not trigger provider ingestion.
`humidity_pct` is the daily mean. `humidity_min_pct`, `humidity_max_pct`,
`provider_elevation_m` and `et0_mm` may be null. Humidity is %, wind is at 2 m in m/s, solar
radiation is MJ/m²/day and precipitation/ET₀ are mm/day.

- `et0_mm` is the **provider's** ET₀, kept for comparison. Recommendations use DalaSu's own ET₀.
- `kind`: `forecast` is a day that had not ended when it was fetched. `analysis` is a past day from
  the provider's weather model; it is not a measurement. `observed` is reserved for station data.
- `issued_at` equals `fetched_at` for Open-Meteo, because its forecast response has no model run
  time. All rows of one fetch share the same value.

### Weather refresh

`GET /weather` is read-only. Only a recommendation POST contacts the provider, before it takes the
field-row lock:

1. Find the dates needed: from `balance_start_date` to the last target date.
2. If the latest stored forecast is **less than 6 hours old** and every date is covered, use it
   without a provider call.
3. Otherwise call the provider once, with a total timeout of **8 seconds** and no retry. History
   requests share this limit.
4. If the call fails or leaves gaps, use stored data when its forecast is **at most 24 hours old**
   and every date is covered. Rows then carry the warning `weather_stored_fallback`.
5. Otherwise return `503 WEATHER_UNAVAILABLE` and write no recommendation.

A date is covered by a `forecast` row (today and later) or an `analysis` row (past days). A past day
may also use its `forecast` row from the fetch being used, so data fetched before midnight still
works after it. Stored `analysis` rows have no age limit. For this reason each fetch requests eight
forecast days, one more than the window.

The 3-second target of NFR-05 applies to requests served from fresh stored weather. A request that
calls the provider may exceed it: single test calls took 2–6 seconds on 2026-12-31. Neither case has
been measured on a running service.

### Provider: Open-Meteo

| Need | Request | Stored `source` |
|---|---|---|
| Forecast and up to 92 past days | Forecast API, `forecast_days=8`, `past_days` | `open-meteo` |
| Older days | Archive API, `start_date`, `end_date` | `open-meteo-archive` |

Send the field's coordinates, `timezone` = the field's time zone and `wind_speed_unit=ms`.

| Open-Meteo daily variable | Unit | Column | Documentation |
|---|---|---|---|
| `temperature_2m_min`, `temperature_2m_max` | °C | `tmin_c`, `tmax_c` | Docs table |
| `relative_humidity_2m_mean`, `_min`, `_max` | % | `humidity_pct`, `humidity_min_pct`, `humidity_max_pct` | Confirmed by live API, not found in the docs tables |
| `wind_speed_10m_mean` | m/s at 10 m | `wind_2m_ms`, after [conversion to 2 m](19-fao56-calculation-rules.md#21-wind-at-2-m-eq-47) | Confirmed by live API, not found in the docs tables |
| `shortwave_radiation_sum` | MJ/m² | `solar_radiation_mj_m2` | Docs table |
| `precipitation_sum` | mm | `precipitation_mm` | Docs table |
| `et0_fao_evapotranspiration` | mm | `et0_mm` | Docs table |
| `elevation` (response field) | m | `provider_elevation_m` | Confirmed by live API |

Checked on 2026-12-31 against the live API and the
[source of the official docs](https://github.com/open-meteo/open-meteo-website). A missing humidity
minimum or maximum is stored as null; a day missing any other value except `et0_mm` counts as a gap.

**Terms of use.** The free API is for **non-commercial use only**, with fewer than 10,000 calls a
day, 5,000 an hour and 600 a minute. Data is licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), so the app must show an attribution to
Open-Meteo. A commercial release needs a paid plan. See the
[terms](https://open-meteo.com/en/terms).

## Seven-day recommendations

`POST /fields/10/plantings/30/recommendations` requires `Idempotency-Key` (see below).
Request:

```json
{"start_date":"2026-06-01","days":7,"method":"auto"}
```

`start_date` is optional (default `current_local_date`) and must equal `current_local_date`;
otherwise `422` for `body.start_date`, and the client reads the field again. `days` is optional and
fixed to 7 (default 7). `method` is optional: `auto` (default) or `fao56`.
Only an open season can be calculated. A closed season returns `409 PLANTING_CLOSED`; a season more
than 30 days past its last crop stage returns `409 SEASON_OVERDUE`.

`201` response (Recommendation window; the daily example is expanded below):

```json
{"planting_id":"30","current_local_date":"2026-06-01","start_date":"2026-06-01","days":7,"warnings":[],"generated_at":"2026-06-01T03:00:00Z","recommendation_ids":["50","51","52","53","54","55","56"],"recommendations_url":"/api/v1/fields/10/plantings/30/recommendations?from=2026-06-01&to=2026-06-07&generated_at=2026-06-01T03%3A00%3A00Z"}
```

The response's `Location` header equals `recommendations_url`. Calculation is
synchronous: write exactly seven rows atomically, with one `generated_at` and
model version, or write none. Serialize runs for a planting and assign a distinct
`generated_at` per run so the returned URL retrieves that exact window.
`warnings` lists each warning used by the rows once. For response time, see [Weather refresh](#weather-refresh).

`GET /fields/10/plantings/30/recommendations?from=2026-06-01&to=2026-06-03`
returns `200`:

```json
{"current_local_date":"2026-06-01","items":[{"id":"50","planting_id":"30","field_id":"10","weather_id":"40","target_date":"2026-06-01","day_offset":0,"generated_at":"2026-06-01T03:00:00Z","model_version":"fao56-v1","method":"fao56","fallback_reason":"hybrid_unavailable","irrigation_mm":0,"irrigation_volume_m3":0,"depletion_mm":60,"assumed_prior_irrigation_mm":0,"effective_precipitation_mm":0,"et0_mm":5.567,"kc":1.203,"ks":1,"etc_mm":6.696,"raw_mm":64.825,"explanation":"Дефицит влаги 60,0 мм ниже порога 64,8 мм. Полив сегодня не нужен.","data_freshness":{"weather_issued_at":"2026-06-01T00:05:00Z","ndvi_date":null,"ndvi_age_days":null},"is_stale":false,"warnings":[],"applicability":"active"},
{"id":"51","planting_id":"30","field_id":"10","weather_id":"41","target_date":"2026-06-02","day_offset":1,"generated_at":"2026-06-01T03:00:00Z","model_version":"fao56-v1","method":"fao56","fallback_reason":"hybrid_unavailable","irrigation_mm":83.37,"irrigation_volume_m3":10004.4,"depletion_mm":66.696,"assumed_prior_irrigation_mm":0,"effective_precipitation_mm":0,"et0_mm":6.276,"kc":1.249,"ks":1,"etc_mm":7.838,"raw_mm":57.975,"explanation":"Дефицит влаги 66,7 мм выше порога 58,0 мм. Планируемый полив: 83,4 мм с учётом эффективности 80%.","data_freshness":{"weather_issued_at":"2026-06-01T00:05:00Z","ndvi_date":null,"ndvi_age_days":null},"is_stale":false,"warnings":[],"applicability":"active"},
{"id":"52","planting_id":"30","field_id":"10","weather_id":"42","target_date":"2026-06-03","day_offset":2,"generated_at":"2026-06-01T03:00:00Z","model_version":"fao56-v1","method":"fao56","fallback_reason":"hybrid_unavailable","irrigation_mm":0,"irrigation_volume_m3":0,"depletion_mm":7.838,"assumed_prior_irrigation_mm":83.37,"effective_precipitation_mm":0,"et0_mm":6.23,"kc":1.274,"ks":1,"etc_mm":7.94,"raw_mm":57.361,"explanation":"Дефицит влаги 7,8 мм ниже порога 57,4 мм, если предложенный полив 83,4 мм будет выполнен.","data_freshness":{"weather_issued_at":"2026-06-01T00:05:00Z","ndvi_date":null,"ndvi_age_days":null},"is_stale":false,"warnings":[],"applicability":"active"}],"next_cursor":null}
```

The numbers come from the synthetic
[seven-day example](19-fao56-calculation-rules.md#8-seven-day-example).

Required `from`/`to` define an inclusive 1–7 day range. Reads may extend beyond
the current season end to preserve access to forecasts made before closure;
this does not authorize calculation or actual irrigation outside the season. Optional
`generated_at` selects an exact run; without it select the latest row per target
date by `generated_at DESC, id DESC`. Sort by target date ascending. Missing
results return an empty/partial list, never cause a calculation. The URL from the POST
response returns seven objects of this same shape, with IDs 50–56 and dates June 1–7.

Calculation and response rules:

- **v1 always calculates with FAO-56.** `auto` returns `method: "fao56"` with `fallback_reason:
  "hybrid_unavailable"` until a hybrid model is validated on Open-Meteo inputs. A requested
  `fao56` has a null fallback reason. `method` always states what actually ran.
- For a later hybrid version, reasons are checked in this order: `hybrid_unavailable`,
  `ndvi_missing`, `ndvi_stale`. NDVI is stale when its age at the local calculation date is
  **greater than 5 days**; exactly 5 days remains eligible. Future NDVI dates are invalid. A
  successful hybrid has a null fallback reason. Hybrid output is actual ET and is never multiplied
  by Kc or Ks.
- **Today or planned.** `day_offset` is the number of days after the run's start date. A row is
  today's advice only when `day_offset` is 0 and `target_date` equals `current_local_date`. Every
  other row is a plan. When `assumed_prior_irrigation_mm` is above 0, the plan assumes that this
  gross depth, suggested earlier in the same run, was applied; the client must say so. A new run
  uses only the journal.
- `warnings` is an array of codes, empty when there are none: `weather_stored_fallback` (the
  provider failed and stored weather was used) and `crop_stages_ended` (the day is after the last
  crop stage).
- NDVI date/age are null in v1. Weather issue time is always present.
  Resolve mandatory weather for all dates before writing. Missing weather returns
  `503 WEATHER_UNAVAILABLE`, never fabricated zero precipitation/temperature.
  A calculation failure returns `503 CALCULATION_UNAVAILABLE` without partial rows.
- The server's configured provider policy chooses forecast source and latest
  eligible revision at the calculation cutoff. Store exact weather IDs, the
  cutoff, model/configuration versions and policy in `input_snapshot`.
- `irrigation_mm` is **gross applied depth**, not net requirement. On June 2 the net refill
  is 66.696 mm: 66.696 / 0.8 = 83.37 mm gross, and 83.37 × 12 × 10 = 10004.4 m³.
  Zero is a valid recommendation. v1 sets no maximum dose.
- `depletion_mm` is after that day's rain and logged irrigation, and before that day's suggested
  irrigation and ETc. Irrigation is suggested when `depletion_mm >= raw_mm`. `etc_mm` = `kc` ×
  `et0_mm` without water stress; the balance uses `ks` × `etc_mm`. See the
  [order of steps](19-fao56-calculation-rules.md#6-daily-water-balance).
- Snapshot the full initial balance, soil/crop values, incorporated actual events,
  NDVI or absence, weather revisions, and calculation conventions. Internal
  `input_snapshot` is not exposed as an untyped client-facing object.
- Actual irrigation, not prior suggested quantities, updates the historical
  balance. Suggested irrigation is a planning assumption for later days of the same
  run, recorded in the snapshot; it never becomes an actual event.
- `applicability` is derived at read time in this order: `outside_season` when
  the target date is outside the current inclusive planting interval; `historical`
  when the season is closed or the target date is before the field's current
  date; otherwise `active`. Only active, non-stale rows may be presented as
  current irrigation advice. Closing a season does not itself mark inputs stale.
- `is_stale` means the stored calculation predates a change to balance inputs;
  it does **not** promise that the result can be recalculated. On event creation
  or a change to `occurred_at`, `applied_mm` or `efficiency`, conservatively mark
  all prior runs of that planting stale. Notes-only or recommendation-link-only
  corrections do not affect the balance, and neither do events that are before
  `balance_start_date` both before and after the change. Each balance change adds 1 to
  `plantings.journal_revision` in the same transaction, and each run stores the value it used.
  A row is stale when its value is lower than the current one. These columns are planned.
- For an open season, a new POST computes today's seven-day window from the
  corrected journal and creates new rows with `is_stale: false`. Prior rows and
  snapshots retain their original inputs and stale status; past target dates are
  not recomputed. For a closed season, historical journal corrections remain
  permitted, but historical recalculation is outside v1 and POST still returns
  `409 PLANTING_CLOSED`. The client displays stale historical results as such
  without offering a recalculation action for that season.

For example, an August 20 run covers August 20–26. Closing the season on
August 20 succeeds if there are no actual irrigations after that local date.
Reading the original run URL still returns all seven rows: August 20 is
`historical`, August 21–26 are `outside_season`. Correcting an August 20
irrigation afterwards makes those prior rows `is_stale: true`, preserves their
snapshots and does not reopen the season. A new season may start August 21;
retained forecasts from the previous season do not cause a planting overlap.

## Irrigation journal

`POST /fields/10/plantings/30/irrigations` with `Idempotency-Key`:

```json
{"recommendation_id":"51","occurred_at":"2026-06-02T09:00:00+05:00","applied_mm":22.5,"efficiency":0.8,"notes":"Утренний полив"}
```

`201` response (Irrigation):

```json
{"id":"60","planting_id":"30","recommendation_id":"51","occurred_at":"2026-06-02T04:00:00Z","applied_mm":22.5,"efficiency":0.8,"applied_volume_m3":2700,"notes":"Утренний полив","created_at":"2026-06-02T04:05:00Z","updated_at":"2026-06-02T04:05:00Z"}
```

This farmer applied less than suggested: 22.5 mm × 0.8 = 18 mm of effective water and
22.5 × 12 × 10 = 2700 m³. The next calculation uses these 18 mm, not the suggestion.

`recommendation_id` and `notes` are optional/nullable (default null).
`efficiency` is optional on creation and defaults to the planting's efficiency;
persist its resolved value. Require `applied_mm > 0`, `0 < efficiency <= 1`.
The event timestamp cannot be in the future and its local date must be within
the inclusive planting interval. A linked recommendation must belong to this
planting (`404` otherwise); actual date/amount may differ from the suggestion.
Multiple events may reference one recommendation. Closed seasons accept journal
additions/corrections within their inclusive dates, provided the field is not
archived; this updates recorded facts without reopening the season. The stale
history policy above applies, with no historical recalculation endpoint in v1.

`GET /fields/10/plantings/30/irrigations?from=2026-06-01&to=2026-06-30&limit=20`
returns `{"items":[<Irrigation above>],"next_cursor":null}`. `from`/`to` are optional
only as a pair, default the entire season, and filter inclusive local dates.

`PATCH /fields/10/plantings/30/irrigations/60` with `Idempotency-Key` accepts any
nonempty subset of the POST properties. Only notes/recommendation_id accept null.
Request `{"applied_mm":20,"notes":"Уточнено по счётчику"}` returns Irrigation with
`applied_mm: 20`, `applied_volume_m3: 2400`, the new notes and updated server
`updated_at`. All other properties are unchanged. Concurrent corrections are
serialized and applied in commit order. Preserve old recommendation snapshots;
any subsequent calculation allowed for an open season uses corrected event
values. Closed-season results remain historical as specified above. `updated_at` and durable
revision tracking require a follow-up migration before implementing corrections.

## Retry behavior and errors

`Idempotency-Key` is required for recommendation POST and irrigation POST/PATCH.
Use a new key for each intended operation; reuse it only for retries with the same request.

| Rule | Definition |
|---|---|
| Key format | UUID in the 36-character form, compared in lowercase. Missing or malformed: `422` |
| Scope | Authenticated user + HTTP method + full path with IDs. The same key in another scope is independent |
| Body hash | SHA-256 (lowercase hex) of the received JSON body in canonical form ([RFC 8785](https://www.rfc-editor.org/rfc/rfc8785)): key order, spaces and `22.50` or `22.5` do not matter; leaving out an optional property does |
| Stored response | Status, body and `Location` of a **successful** operation only |
| Retention | 24 hours after completion; then the key may execute again |
| Lock | 60 seconds for an operation in progress |

Example: the recommendation request above has the canonical body
`{"days":7,"method":"auto","start_date":"2026-06-01"}` and the hash
`cb6437e8b89d75b6ab0f6be641a5ce2b037c2398a2490e423b254bf1295350ec`.

Processing order, after authentication and key validation:

1. Insert a row with status `in_progress`, a random lock token and a lock end time, and commit it.
   A unique constraint on the scope lets only one request win.
2. If the row exists with another body hash, return `409 IDEMPOTENCY_CONFLICT`.
3. If it is `completed`, return the stored status and body without another write, even if business
   data has changed since. `current_local_date` in a replay is the original date.
4. If it is `in_progress` and locked, return `409 REQUEST_IN_PROGRESS` with `Retry-After: 1`. If the
   lock has expired, one request takes it over with a new token.
5. Write the domain rows and mark the key `completed` in **one transaction**, only if the lock token
   still matches. A slow request that lost its lock therefore writes nothing.
6. On any error, roll back and delete the `in_progress` row, so the client can retry with the same
   key.

This needs the planned `idempotency_keys` table; the current schema does not have it.
Other POST endpoints are not automatically retry-safe: reconcile by GET before
repeating an ambiguous submission. Empty PATCH requests return `422`.

All errors use the same envelope, including validation errors (normalize
FastAPI's default validation format). Example `422`:

```json
{"error":{"code":"VALIDATION_ERROR","message":"Request validation failed","details":[{"field":"body.applied_mm","message":"Must be greater than 0"}],"request_id":"req-demo-001"}}
```

Example `404` for an inaccessible field or nested resource:

```json
{"error":{"code":"RESOURCE_NOT_FOUND","message":"Resource not found","details":[],"request_id":"req-demo-002"}}
```

`request_id` is an opaque server-generated trace identifier, also returned in
`X-Request-ID` on success and error. `details` is always an array; do not include
passwords, tokens, SQL, stack traces or another user's resource values.

| Status | Machine code | Meaning |
|---|---|---|
| 400 | `INVALID_JSON` | Body cannot be parsed |
| 401 | `UNAUTHORIZED`, `INVALID_CREDENTIALS` | Missing/invalid token or failed login |
| 404 | `RESOURCE_NOT_FOUND` | Missing/inaccessible resource or reference |
| 409 | `EMAIL_EXISTS`, `OPEN_PLANTING`, `PLANTING_OVERLAP`, `PLANTING_CLOSED`, `SEASON_OVERDUE`, `SEASON_HAS_LATER_RECORDS`, `FIELD_ARCHIVED` | State conflict described above |
| 409 | `IDEMPOTENCY_CONFLICT`, `REQUEST_IN_PROGRESS` | Retry conflict |
| 415 | `UNSUPPORTED_MEDIA_TYPE` | Non-JSON request body |
| 422 | `VALIDATION_ERROR` | Invalid/missing properties, bounds, dates or query parameters |
| 429 | `RATE_LIMITED` | Request limit exceeded; include `Retry-After` seconds |
| 500 | `INTERNAL_ERROR` | Unexpected failure; generic message |
| 503 | `WEATHER_UNAVAILABLE`, `CALCULATION_UNAVAILABLE` | Cannot produce a complete recommendation window |

## Implementation acceptance checklist

- Generate OpenAPI from the eventual FastAPI request/response models and check
  that every route, example, status and nullable property matches this contract.
- Verify cross-user and cross-field access returns `404` on every nested route.
- Exercise create field → soil → planting → seven-day recommendation → irrigation
  → recalculation, including persistence after restart (FR-09/FR-10).
- Reproduce every example in the [calculation rules](19-fao56-calculation-rules.md) within its tolerance.
- Test weather refresh at 6 and 24 hours, provider timeout, and data fetched before local midnight.
- Test all four answers in [Starting the water balance](#starting-the-water-balance).
- Test the last accepted and first rejected day after the crop stages end.
- When a hybrid is added, test exactly-five-day and six-day NDVI.
- Test absent weather, local midnight boundaries,
  gross/net units, overlapping seasons and archived-field write rejection.
- Verify concurrent retries create one event/run, corrected events invalidate
  old results, and transaction failures leave no partial seven-day results.
- Calculate August 20–26, close on August 20 with no later actual events,
  and verify the original run URL remains readable with historical/outside-season
  applicability. An August 21 planting must succeed; an August 21 actual
  irrigation in the old season must fail. A later actual event must block closure.
- Correct an irrigation in a closed season: prior runs become stale, snapshots
  remain unchanged and calculation POST returns `409 PLANTING_CLOSED`. Verify
  an open-season correction only produces a new current window on the next POST,
  and a notes-only correction does not mark runs stale.
- Add the [planned migrations](16-database-schema.md#planned-changes-dal-57-not-implemented-yet);
  do not claim these behaviors are implemented by the current schema.
- Measure NFR-05 on a documented deployment, separately with fresh stored weather and
  with a provider call. Contract examples alone do not establish model accuracy.
