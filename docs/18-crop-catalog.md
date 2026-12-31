# Crop catalog (fao56-kz-v1)

Status: seeded by [migration 003](../db/migrations/003_seed_crops.sql) (Alembic revision
`0003`) and served by `GET /api/v1/crops` ([API contract](17-api-contract.md)). The catalog
is shared, read-only reference data; plantings reference one immutable crop row.

## Source

FAO Irrigation and Drainage Paper 56, *Crop evapotranspiration* (Allen et al., 1998):

- Table 12: single crop coefficients Kc ini, Kc mid and Kc end
- Table 11: lengths of the four crop development stages
- Table 22: maximum effective root depth Zr and depletion fraction p

Values were read from FAO's online edition and checked against the PDF.

## Crops

Crops follow the irrigated crops reported in the farmer survey
([evidence of relevance](02-evidence-of-relevance.md)) and grown in southern Kazakhstan.

| Code | RU / KK | Kc ini | Kc mid | Kc end | Init/Dev/Mid/Late (days) | Table 11 row | Zr (m) | p |
|---|---|---|---|---|---|---|---|---|
| `cotton:fao56-kz-v1` | Хлопчатник / Мақта | 0.35 † | 1.175 (1.15–1.20) | 0.60 (0.70–0.50) | 30/50/55/45 = 180 | April, Texas | 1.0 (1.0–1.7) | 0.65 |
| `tomato:fao56-kz-v1` | Томат / Қызанақ | 0.6 † | 1.15 | 0.80 (0.70–0.90) | 35/40/50/30 = 155 | Apr/May, Calif. | 0.7 (0.7–1.5) | 0.40 |
| `sweet_pepper:fao56-kz-v1` | Сладкий перец / Тәтті бұрыш | 0.6 † | 1.05 | 0.90 | 30/35/40/20 = 125 | April/June, Europe and Medit. ‡ | 0.5 (0.5–1.0) | 0.30 |
| `maize_grain:fao56-kz-v1` | Кукуруза на зерно / Дәнді жүгері | 0.3 † | 1.20 | 0.35 (0.60–0.35) | 30/40/50/30 = 150 | April, Spain; Calif. | 1.0 (1.0–1.7) | 0.55 |
| `potato:fao56-kz-v1` | Картофель / Картоп | 0.5 † | 1.15 | 0.75 | 25/30/45/30 = 130 | May, Continental | 0.4 (0.4–0.6) | 0.35 |
| `sugar_beet:fao56-kz-v1` | Сахарная свёкла / Қант қызылшасы | 0.35 | 1.20 | 0.70 | 50/40/50/40 = 180 | April, Idaho | 0.7 (0.7–1.2) | 0.55 |
| `cucumber:fao56-kz-v1` | Огурец / Қияр | 0.6 | 1.00 | 0.75 | 20/30/40/15 = 105 | June/Aug, Arid Region § | 0.7 (0.7–1.2) | 0.50 |

† Table 12 prints no Kc ini on the crop row; the value is the crop group row's
(Fibre Crops 0.35, Solanum Family 0.6, Cereals 0.3, Roots and Tubers 0.5).
‡ Init is printed "25/30" with total 125; 30 is used because it matches the total.
§ Table 11 has no spring-planting cucumber row; the summer arid-region row is used.

## Selection rules

FAO-56 gives ranges and several regional rows, so one value is chosen by fixed rules,
recorded in each row's `source` text:

- **Kc:** a printed range becomes its midpoint. Exception: maize Kc end is 0.35, the
  Table 12 value for grain dried in the field before harvest.
- **Stage lengths:** the Table 11 row with spring planting (April/May) in a continental or
  arid climate where one exists. FAO-56 has no Kazakhstan rows, so these are approximations
  until local planting and harvest dates are available.
- **Root depth:** the lower bound of the Table 22 range, which Table 22 recommends for
  irrigation scheduling (the upper bound is for modelling and rainfed conditions).
- **Depletion fraction:** the Table 22 value as printed.

## Values are not climate-adjusted

Table 12 Kc mid and Kc end apply to a sub-humid climate (RHmin ≈ 45%, u2 ≈ 2 m/s), and
Table 22 p applies at ETc ≈ 5 mm/day. Southern Kazakhstan is drier and often windier, so
Kc mid/Kc end are usually higher there. The catalog stores the standard values. The ETc
calculation (FR-05) must apply the weather-dependent adjustments for each day: FAO-56
Eq. 62 for Kc mid, Eq. 65 for Kc end (only when the table value is ≥ 0.45), and
p = p(Table 22) + 0.04 (5 − ETc), limited to 0.1–0.8. Kc ini is not climate-adjusted. Formulas and
examples are in the [calculation rules](19-fao56-calculation-rules.md#32-climate-adjustment-eq-62-and-eq-65).

## Planned: crop height (NOT implemented yet)

Eq. 62 and Eq. 65 need the crop height h, which the catalog does not store. A future migration adds
`crops.height_m` and fills it once from the "Maximum Crop Height" column of FAO-56 Table 12:

| Code | h (m) |
|---|---|
| `cotton:fao56-kz-v1` | 1.35 (midpoint of 1.2–1.5) |
| `tomato:fao56-kz-v1` | 0.6 |
| `sweet_pepper:fao56-kz-v1` | 0.7 |
| `maize_grain:fao56-kz-v1` | 2.0 |
| `potato:fao56-kz-v1` | 0.6 |
| `sugar_beet:fao56-kz-v1` | 0.5 |
| `cucumber:fao56-kz-v1` | 0.3 |

## Known limitations: crops not included

- **Rice** grows in flooded paddies. FAO-56 gives its p as 0.20 *of saturation*, so the
  root-zone depletion balance (TAW/RAW) used by DalaSu does not describe it.
- **Wheat** (winter wheat) is mostly rainfed in the south and has a 240+ day season over
  winter. Its Table 12 Kc ini also depends on frozen versus non-frozen soil. Spring wheat
  has no labelled Table 11 row.

## Versioning

Rows are immutable: never edit a seeded crop. To change parameters, add a migration
that inserts rows with a new `version` (and codes such as `cotton:fao56-kz-v2`), keeping
old rows for existing plantings.

**One exception:** the migration that adds `height_m` also fills it for the existing `fao56-kz-v1`
rows. This adds a missing parameter and changes no stored value, and no recommendation has been
calculated from these rows yet. After that migration, `height_m` is immutable too.

The `0003` downgrade deletes `fao56-kz-v1` rows and fails
while any planting references them.
