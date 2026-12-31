# FAO-56 calculation rules (fao56-v1)

Status: rules agreed for implementation, 2026-12-31 (DAL-57). **No service calculates a
recommendation yet.** Only the ET₀ equation itself exists in code
([penman_monteith.py](../src/ml/fao56/penman_monteith.py)); everything else here is follow-up
work. The [API contract](17-api-contract.md) says what the endpoints accept and return; this
document says how the numbers are produced.

Source: FAO Irrigation and Drainage Paper 56 (Allen et al., 1998), called FAO-56 below:
[Chapter 3](https://www.fao.org/4/x0490e/x0490e07.htm) (radiation, humidity, wind),
[Chapter 4](https://www.fao.org/4/x0490e/x0490e08.htm) (ET₀),
[Chapter 6](https://www.fao.org/4/x0490e/x0490e0b.htm) (Kc) and
[Chapter 8](https://www.fao.org/4/x0490e/x0490e0e.htm) (water balance).

Examples marked **FAO** reproduce a printed FAO-56 example. Examples marked **synthetic** use
invented inputs and only test arithmetic. Neither shows accuracy for Kazakhstan.

## 1. Inputs and fixture

| Symbol | Meaning | Unit | Stored in |
|---|---|---|---|
| Tmax, Tmin | Daily air temperature | °C | `weather_daily` |
| RHmin, RHmax, RHmean | Daily relative humidity | % | `weather_daily` (min and max are planned columns) |
| u₂ | Daily mean wind at 2 m | m/s | `weather_daily.wind_2m_ms` |
| Rs | Daily solar radiation | MJ/m²/day | `weather_daily` |
| P | Daily precipitation | mm | `weather_daily` |
| φ, z | Latitude, elevation | degrees, m | `fields` |
| Kc ini, Kc mid, Kc end, stage lengths, Zr, p, h | Crop parameters | –, days, m, –, m | `crops` (h is a planned column) |
| θFC, θWP | Field capacity, wilting point | m³/m³ | `soil` |

**Synthetic fixture**, used by every example marked synthetic unless it states other inputs,
and by the [API contract](17-api-contract.md):

- Field: latitude 43.25, elevation 800 m, area 12 ha.
- Crop `maize:demo-v1`: Kc 0.3 / 1.2 / 0.35, stages 20/30/40/30 days, Zr 1 m, p 0.5, h 2 m.
- Soil: θFC 0.30, θWP 0.15. Irrigation efficiency 0.8.
- `planted_on` 2026-04-15, `balance_start_date` 2026-06-01, `initial_depletion_mm` 60.
- Weather for June 1: Tmin 15, Tmax 28, RHmin 26, RHmax 64, RHmean 45, u₂ 2, Rs 22, P 0.

## 2. Reference evapotranspiration ET₀

DalaSu calculates its **own** ET₀. The provider's value (`weather_daily.et0_mm`) is stored for
comparison only and never enters the balance.

### 2.1 Wind at 2 m (Eq. 47)

`u₂ = u_z × 4.87 / ln(67.8 z − 5.42)`. Open-Meteo gives wind at 10 m, so the factor is 0.748.
Convert once, at ingestion; `wind_2m_ms` already holds the 2 m value.

- In the ET₀ equation only, use `max(u₂, 0.5)`. FAO-56 Chapter 3 recommends this limit for calm
  air. The stored value is not changed.
- **FAO** Example 18: 2.778 m/s at 10 m → **2.078 m/s**.
- Synthetic: 2.674 m/s at 10 m → **2.000 m/s**.
- Synthetic limit: June 1 weather with u₂ = 0.2 gives ET₀ = **4.232 mm/day** (3.920 without the limit).

### 2.2 Atmospheric pressure (Eq. 7) and psychrometric constant (Eq. 8)

`P = 101.3 × ((293 − 0.0065 z) / 293)^5.26` in kPa; `γ = 0.665×10⁻³ × P` in kPa/°C.

- Use `fields.elevation_m`. When it is null, use the elevation Open-Meteo returned with the
  weather (`provider_elevation_m`). When both are null, the calculation fails with
  `503 CALCULATION_UNAVAILABLE`; never assume sea level.
- **FAO** Example 2: z = 1800 m → P = **81.8 kPa**, γ = **0.054 kPa/°C**.
- Synthetic: z = 800 m → **92.194 kPa**. With null field elevation and provider elevation
  834 m → **91.822 kPa**.

### 2.3 Actual vapour pressure ea (Eq. 17, fallback Eq. 19)

`e°(T) = 0.6108 × exp(17.27 T / (T + 237.3))` in kPa (Eq. 11).

- Normal case, Eq. 17: `ea = (e°(Tmin) × RHmax/100 + e°(Tmax) × RHmin/100) / 2`.
- If RHmin or RHmax is null, Eq. 19: `ea = RHmean/100 × (e°(Tmax) + e°(Tmin)) / 2`. FAO-56
  calls Eq. 19 less desirable. Record the equation used in `input_snapshot`.
- **FAO** Example 5: Tmin 18, Tmax 25, RHmax 82, RHmin 54 → **1.70 kPa**.
- Synthetic, June 1: Eq. 17 → **1.037 kPa**; Eq. 19 → **1.234 kPa**, which lowers ET₀ from
  5.567 to **5.353 mm/day**.

### 2.4 Net radiation Rn from solar radiation Rs

J is the day of the year (1–366), φ the latitude in radians.

| Step | Formula | FAO-56 | June 1 fixture (synthetic) |
|---|---|---|---:|
| Inverse distance | `dr = 1 + 0.033 cos(2πJ/365)` | Eq. 23 | 0.9714 |
| Declination | `δ = 0.409 sin(2πJ/365 − 1.39)` | Eq. 24 | 0.3850 rad |
| Sunset angle | `ωs = arccos(−tan φ tan δ)` | Eq. 25 | 1.9619 rad |
| Extraterrestrial | `Ra = (24×60/π) × 0.0820 × dr × (ωs sin φ sin δ + cos φ cos δ sin ωs)` | Eq. 21 | 41.2205 |
| Clear sky | `Rso = (0.75 + 2×10⁻⁵ z) × Ra` | Eq. 37 | 31.5749 |
| Net shortwave | `Rns = (1 − 0.23) × Rs` | Eq. 38 | 16.9400 |
| Net longwave | `Rnl = σ × (TmaxK⁴ + TminK⁴)/2 × (0.34 − 0.14√ea) × (1.35 Rs/Rso − 0.35)` | Eq. 39 | 4.3224 |
| Net radiation | `Rn = Rns − Rnl` | Eq. 40 | **12.6176** |

Radiation is in MJ/m²/day, σ = 4.903×10⁻⁹ MJ K⁻⁴ m⁻² day⁻¹, TK = °C + 273.16.

- Limit Rs/Rso to at most 1.0, as FAO-56 requires. No lower limit is applied.
- Limit the arccos argument to −1…1. If Rso is 0 (polar night), return
  `503 CALCULATION_UNAVAILABLE`.
- **FAO** Example 8: 3 September, 20° S → Ra = **32.2**.
- **FAO** Example 18: Rs 22.07, 50.8° N, 6 July → Rn = **13.28**.

### 2.5 ET₀ (Eq. 6)

`ET₀ = (0.408 Δ (Rn − G) + γ × 900/(T + 273) × u₂ × (es − ea)) / (Δ + γ (1 + 0.34 u₂))` in mm/day,
with T = (Tmax + Tmin)/2, Δ from Eq. 13 at T, es from Eq. 12, and G = 0 for a daily step (Eq. 42).

- A negative result is set to 0 by the service. The function `et0_daily` does not do this, and
  research code keeps negative values.
- Any missing or non-finite input fails the calculation; nothing is filled in.
- **FAO** Example 18, including steps 2.1–2.4: **3.88 mm/day** (printed as 3.9). The unit test
  [test_penman_monteith.py](../tests/test_penman_monteith.py) already covers Eq. 6 with the
  printed Rn.
- Synthetic, June 1 → **5.567 mm/day**.
- Synthetic winter day (Tmin −18, Tmax −10, RHmin 85, RHmax 95, u₂ 0.5, Rn −2, z 800): the
  equation gives −0.126, the service uses **0.000**.

## 3. Crop coefficient Kc

### 3.1 Day number and stages

`i = date − planted_on + 1`, so the planting day is day 1. Days are always counted from
`planted_on`, even when the balance starts later. With stage lengths Li, Ld, Lm, Ll:

| Stage | Days | Kc (Eq. 66) |
|---|---|---|
| Initial | 1 … Li | Kc ini |
| Development | Li+1 … Li+Ld | `Kc ini + (i − Li)/Ld × (Kc mid − Kc ini)` |
| Mid-season | next Lm days | Kc mid |
| Late | next Ll days | `Kc mid + (i − Li − Ld − Lm)/Ll × (Kc end − Kc mid)` |
| After the last stage | up to 30 more days | Kc end, with warning `crop_stages_ended` |

- **FAO** Example 28 (dry bean, 25/25/30/20 days, Kc 0.15/1.19/0.35): day 20 → **0.15**,
  day 40 → **0.77**, day 70 → **1.19**, day 95 → **0.56**.
- Synthetic, demo maize with catalog Kc: day 1 → **0.300**, day 20 → **0.300**, day 21 →
  **0.330**, day 48 → **1.140**, day 50 → **1.200**, day 91 → **1.172**, day 120 → **0.350**,
  day 121 → **0.350**.

**End of stages.** Let L be the sum of the four lengths. The check uses the day number of
`start_date`: up to L + 30 the full seven days are calculated; from L + 31 the API returns
`409 SEASON_OVERDUE`. For demo maize (L = 120) day **150** is accepted and day **151** is
rejected. The 30 days are a DalaSu product rule, not an FAO-56 value.

### 3.2 Climate adjustment (Eq. 62 and Eq. 65)

`Kc mid = Kc mid(table) + (0.04 (u₂ − 2) − 0.004 (RHmin − 45)) × (h/3)^0.3` (Eq. 62).
Eq. 65 has the same form for Kc end.

- Limit u₂ to 1–6 m/s and RHmin to 20–80% before use. FAO-56 gives h from 0.1 to 10 m.
- Kc ini is **not** climate-adjusted.
- Adjust Kc end only when the table value is ≥ 0.45. Below that, use the table value.
- If RHmin is null, estimate it with Eq. 63: `RHmin = e°(Tdew)/e°(Tmax) × 100`, where e°(Tdew)
  is ea from Eq. 19.
- Adjust first, then interpolate between the adjusted values.
- **Deviation from FAO-56:** FAO-56 uses u₂ and RHmin averaged over the stage. DalaSu uses the
  values of each day, because the rest of the stage is unknown when a forecast is made. Kc
  therefore changes a little from day to day.
- **FAO** Example 27 (maize, h 2 m): u₂ 1.3, RHmin 75 → **1.07**; u₂ 4.6, RHmin 44 → **1.30**.
- Synthetic: Kc end 0.60, h 1.35 m, u₂ 3, RHmin 25 → **0.694**. Kc end 0.35 → stays **0.350**.
- Synthetic limits: maize Kc mid 1.2, u₂ 0.4, RHmin 12 → calculated with 1 and 20 → **1.253**.
- Synthetic, Eq. 63: June 1 without RHmin and RHmax → RHmin = **32.7%**.
- Synthetic, June 1 (day 48): adjusted Kc mid 1.2673 → Kc = **1.203**.

## 4. Crop evapotranspiration ETc and water stress Ks

- `ETc = Kc × ET₀` (Eq. 58), in mm/day. This unstressed value is returned as `etc_mm` and is
  used to adjust p.
- The balance subtracts `Ks × ETc` (Eq. 81).
- `Ks = 1` when D ≤ RAW, otherwise `Ks = (TAW − D) / (TAW − RAW)` (Eq. 84), limited to 0–1.
- D is the depletion of the **same day** after rain, logged irrigation and any suggested
  irrigation, and before that day's ETc (`Da` in section 6). On a day without water this is the
  depletion at the end of the previous day, as in FAO-56 Example 37.
- Synthetic, June 1: 1.203 × 5.567 → ETc = **6.696 mm** (from unrounded values).
- Synthetic: D 80, TAW 150, RAW 69, ETc 6 → Ks = **0.864**, Ks × ETc = **5.185 mm**.
- **FAO** Example 37 (TAW 160, RAW 64, ETc 6, start 55 mm): depletion after 10 days = **104.5 mm**,
  Ks on day 10 = **0.62**.

**Hybrid model.** The hybrid predicts *actual* ET. If it is ever used in production, its output
must not be multiplied by Kc or Ks. It was trained on US-Ne2 tower data, not on Open-Meteo data.

## 5. Soil water: TAW, p and RAW

- `TAW = 1000 × (θFC − θWP) × Zr` in mm (Eq. 82).
- `p_adj = p + 0.04 × (5 − ETc)`, limited to 0.1–0.8 (FAO-56 Table 22, footnote 2, and Chapter 8).
  ETc is the unstressed value of the same day.
- `RAW = p_adj × TAW` (Eq. 83). RAW changes every day.
- Synthetic: TAW = 1000 × 0.15 × 1 = **150 mm**. ETc 6 → p = **0.46**, RAW = **69 mm**.
- Synthetic limits: p 0.30, ETc 12 → **0.10**; p 0.65, ETc 1 → **0.80**.
- Synthetic, June 1: ETc 6.696 → p = 0.4322, RAW = **64.825 mm**.

**Limitation: constant root depth.** Zr is the same for the whole season in v1. Young plants have
shorter roots, so TAW and RAW are overstated early in the season. Early advice may come too
late, and the amount may be too large. Root growth is a follow-up task.

## 6. Daily water balance

FAO-56 Eq. 85, with runoff and capillary rise set to 0. Depletion is always between 0 and TAW
(Eq. 86). Run these steps for each day, in this order:

| Step | Calculation |
|---|---|
| 1 | `Dstart` = `Dend` of the previous day. On `balance_start_date`, `Dstart = initial_depletion_mm` |
| 2 | Calculate ET₀, Kc, ETc, p_adj and RAW for the day |
| 3 | Effective rain: `Pe = P` if `P ≥ 0.2 × ET₀`, otherwise 0 |
| 4 | Logged irrigation: `Ilog` = sum of `applied_mm × efficiency` of the day's journal events |
| 5 | `Db = max(0, Dstart − Pe − Ilog)`. **This is the returned `depletion_mm`** |
| 6 | Only on the seven recommendation days: if `Db ≥ RAW`, then `net = Db`, otherwise `net = 0` |
| 7 | `Da = Db − net`; calculate Ks from `Da` |
| 8 | `Dend = Dstart − Pe − Ilog − net + Ks × ETc`, limited to 0…TAW |
| 9 | Deep percolation: `DP = max(0, Pe + Ilog + net − Dstart − Ks × ETc)` (Eq. 88) |

So `depletion_mm` is **after** that day's rain and logged irrigation, and **before** both that
day's suggested irrigation and that day's ETc. Rain and irrigation count as falling early in the
day, as in FAO-56 Example 38, even if a journal event happened in the evening.

- Days are local calendar days of the field. Group journal events by local date.
- Rain below 0.2 × ET₀ is ignored, because FAO-56 says it normally evaporates. Synthetic:
  ET₀ 5.692 → limit 1.138 mm, so 0.8 mm of rain gives Pe = **0**.
- Synthetic, logged irrigation: 22.5 mm at efficiency 0.8 adds **18 mm**; depletion 60 → **42 mm**.
- Synthetic, deep percolation: Dstart 10, rain 40, ETc 6 → DP = **24 mm**, Dend = **0**.
- Runoff and capillary rise are not modelled. Heavy rain on a slope, or shallow groundwater, will
  make the result wrong.

### 6.1 Start of the balance

- `planted_on ≤ balance_start_date ≤ current_local_date`. The default is `planted_on`.
- `initial_depletion_mm` is the deficit at the **start** of `balance_start_date`, from 0 to TAW.
- Journal events before `balance_start_date` are stored, but do not affect the balance.
- Synthetic: last full irrigation on May 31 → `balance_start_date` June 1,
  `initial_depletion_mm` 0. After June 1, depletion = **6.696 mm**.
- Synthetic: 60 mm on June 1 → depletion after June 1 = **66.696 mm**.

How the client asks for these values is described in the
[contract](17-api-contract.md#starting-the-water-balance).

### 6.2 Weather history

Every day from `balance_start_date` to the last target date needs weather. A missing day is
fetched again; if it is still missing, the calculation returns `503 WEATHER_UNAVAILABLE`. Gaps
are never interpolated or filled with zero. Example: balance start June 1 and window
June 10–16 → **16** daily rows are required (9 past days and 7 window days).

## 7. Recommendation

- **When:** on the first day with `Db ≥ RAW`.
- **How much:** `net = Db`, a full refill to field capacity. FAO-56 requires net depth ≤ depletion.
- `irrigation_mm = net / irrigation_efficiency` (gross depth).
- `irrigation_volume_m3 = irrigation_mm × area_ha × 10`, from the rounded `irrigation_mm`.
- Synthetic: Db 66.696 ≥ RAW 57.975 → net 66.696, gross **83.370 mm**, volume **10004.4 m³**.
- v1 has no maximum dose. The amount can be more than the soil absorbs or the equipment applies
  in one day; the client must not present it as a limit-checked dose.

**Later days of the window.** The calculation assumes that every irrigation suggested earlier in
the same window was applied. `assumed_prior_irrigation_mm` is the gross sum of those amounts.
A new calculation starts from the journal only, so ignored advice comes back. Synthetic, the
state after June 2:

| What the farmer logged on June 2 | Ks | Depletion after June 2 |
|---|---:|---:|
| Nothing | 0.905 | **73.791 mm** |
| 22.5 mm (partial) | 1.000 | **56.533 mm** |
| 83.37 mm (as suggested) | 1.000 | **7.837 mm** |

The planned value for June 2 is 7.838 mm. The last row differs by 0.001 mm because the journal
holds the rounded depth 83.37.

## 8. Seven-day example

**Synthetic.** Fixture from section 1, calculated on 2026-06-01.

Weather:

| Date | Tmin | Tmax | RHmin | RHmax | u₂ | Rs | Rain |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2026-06-01 | 15 | 28 | 26 | 64 | 2.0 | 22 | 0 |
| 2026-06-02 | 16 | 30 | 24 | 62 | 2.2 | 24 | 0 |
| 2026-06-03 | 17 | 31 | 22 | 60 | 1.8 | 25 | 0 |
| 2026-06-04 | 16 | 29 | 30 | 70 | 2.5 | 20 | 0.8 |
| 2026-06-05 | 15 | 27 | 35 | 75 | 2.0 | 18 | 0 |
| 2026-06-06 | 13 | 22 | 50 | 90 | 1.5 | 10 | 35 |
| 2026-06-07 | 14 | 26 | 38 | 80 | 1.7 | 21 | 0 |

Result (mm; Dr is `depletion_mm`, irrigation is gross):

| Date | Day | ET₀ | Kc | ETc | Rain | Pe | Dr | RAW | Irrigation | Ks | Dend | DP |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026-06-01 | 48 | 5.567 | 1.203 | 6.696 | 0 | 0 | 60.000 | 64.825 | 0 | 1 | 66.696 | 0 |
| 2026-06-02 | 49 | 6.276 | 1.249 | 7.838 | 0 | 0 | 66.696 | 57.975 | **83.370** | 1 | 7.838 | 0 |
| 2026-06-03 | 50 | 6.230 | 1.274 | 7.940 | 0 | 0 | 7.838 | 57.361 | 0 | 1 | 15.777 | 0 |
| 2026-06-04 | 51 | 5.692 | 1.271 | 7.233 | 0.8 | 0 | 15.777 | 61.602 | 0 | 1 | 23.010 | 0 |
| 2026-06-05 | 52 | 4.712 | 1.235 | 5.821 | 0 | 0 | 23.010 | 70.074 | 0 | 1 | 28.831 | 0 |
| 2026-06-06 | 53 | 2.661 | 1.165 | 3.099 | 35 | 35 | 0.000 | 86.403 | 0 | 1 | 0.000 | 3.069 |
| 2026-06-07 | 54 | 4.677 | 1.214 | 5.678 | 0 | 0 | 0.000 | 70.929 | 0 | 1 | 5.678 | 0 |

What to notice:

- June 1: 60.000 is below 64.825, so there is no irrigation.
- June 2: 66.696 is above 57.975, so the root zone is refilled.
- June 4: 0.8 mm of rain is below 0.2 × ET₀ and is ignored. Mid-season begins (day 51).
- June 6: 35 mm of rain exceeds the deficit. Deep percolation is 35 − 28.831 − 3.099 = 3.069 mm
  (from unrounded values).
- From June 3 on, `assumed_prior_irrigation_mm` is 83.370.

## 9. Rounding and tolerances

- Weather values are rounded once, when stored, to the column precision. Calculations use the
  stored values, so a run can be repeated from its snapshot.
- Nothing is rounded during a calculation. The next day starts from the unrounded `Dend`.
- Results are rounded only when stored or returned, with **half-up** rounding on decimal values
  (`ROUND_HALF_UP`). Examples: 0.0005 → **0.001**, 1.2345 → **1.235**, 2.6745 → **2.675**.

| Field | Decimals | Database type |
|---|---:|---|
| `tmin_c`, `tmax_c`, `humidity_pct`, `humidity_min_pct`, `humidity_max_pct` | 2 | numeric(6,2), numeric(5,2) |
| `wind_2m_ms`, `solar_radiation_mj_m2`, `precipitation_mm` | 3 | numeric(7,3), (8,3), (9,3) |
| `et0_mm`, `etc_mm` | 3 | numeric(8,3) |
| `depletion_mm`, `irrigation_mm`, `effective_precipitation_mm`, `raw_mm`, `assumed_prior_irrigation_mm` | 3 | numeric(9,3) |
| `kc` | 3 | numeric(5,3) |
| `ks` | 3 | numeric(4,3) |
| `irrigation_volume_m3`, `applied_volume_m3` | 3 | not stored |

JSON numbers drop trailing zeros: 83.370 is sent as `83.37`. Explanation texts show depths with
one decimal.

**Test tolerances:** ±0.001 for stored fields against the synthetic examples; ±0.0001 for the
radiation steps in section 2.4. For FAO examples, half of the last printed digit, except ET₀ in
Example 18, which keeps the ±0.1 mm/day of the existing unit test.

## 10. Comparison with the Open-Meteo value (FR-01)

FR-01 allows a difference of at most 0.3 mm/day. The table compares our ET₀ (section 2) with the
provider's `et0_fao_evapotranspiration`. It covers **one location** near Almaty (43.27° N,
76.95° E, 834 m). It is a comparison of two calculations, **not a validation** against
measurements.

| Period | Source | Days | Mean absolute difference | Mean difference (ours − provider) | Largest |
|---|---|---:|---:|---:|---:|
| 2026-04-01 – 2026-09-30 | Archive API | 183 | 0.275 | −0.224 | 0.676 |
| 2026-09-29 – 2026-12-31 | Forecast API, past days | 94 | 0.347 | −0.310 | 0.815 |

Without the 0.5 m/s wind limit of section 2.1, the autumn–winter mean absolute difference is
0.358 mm/day.

Over the growing season the average is below 0.3, but **81 of 183 days** are above it. September
alone averages 0.503 mm/day. Our values are lower in every month. The cause has not been
established. FR-01 does not say whether the limit applies to the average or to each day, so this
is recorded as a risk ([R11](10-project-management-and-risks.md#4-risks)) and the threshold is
unchanged.
