-- Crop catalog version fao56-kz-v1: FAO-56 (Allen et al. 1998) parameters for crops
-- grown under irrigation in southern Kazakhstan. Apply after 002_users_is_active.sql.
-- Selection rules (docs/18-crop-catalog.md): Kc from Table 12 (ranges -> midpoint,
-- Kc ini from the crop group row where the crop row has none), stage lengths from the
-- Table 11 spring-planting row, root depth = Table 22 lower bound (irrigation
-- scheduling), p = Table 22. Values are standard (RHmin 45 percent, u2 2 m/s, ETc 5 mm/day)
-- and are NOT climate-adjusted. Text values must not contain semicolons.
BEGIN;
INSERT INTO crops (code, name_ru, name_kk, kc_initial, kc_mid, kc_end, initial_days,
                   development_days, mid_days, late_days, root_depth_m, depletion_fraction,
                   source, version)
VALUES
('cotton:fao56-kz-v1', 'Хлопчатник', 'Мақта', 0.350, 1.175, 0.600, 30, 50, 55, 45, 1.000, 0.650,
 'FAO-56 (Allen et al. 1998). Table 12: Kc ini 0.35 from the Fibre Crops group row, Kc mid 1.175 = midpoint of 1.15-1.20, Kc end 0.60 = midpoint of 0.70-0.50. Table 11: April, Texas row 30/50/55/45 (180 d). Table 22: Zr lower bound of 1.0-1.7 m, p 0.65. Not climate-adjusted.',
 'fao56-kz-v1'),
('tomato:fao56-kz-v1', 'Томат', 'Қызанақ', 0.600, 1.150, 0.800, 35, 40, 50, 30, 0.700, 0.400,
 'FAO-56 (Allen et al. 1998). Table 12: Kc ini 0.6 from the Solanum Family group row, Kc mid 1.15, Kc end 0.80 = midpoint of 0.70-0.90. Table 11: Apr/May, Calif. USA row 35/40/50/30 (155 d). Table 22: Zr lower bound of 0.7-1.5 m, p 0.40. Not climate-adjusted.',
 'fao56-kz-v1'),
('sweet_pepper:fao56-kz-v1', 'Сладкий перец', 'Тәтті бұрыш', 0.600, 1.050, 0.900, 30, 35, 40, 20, 0.500, 0.300,
 'FAO-56 (Allen et al. 1998). Table 12 (Sweet Peppers, bell): Kc ini 0.6 from the Solanum Family group row, Kc mid 1.05, Kc end 0.90. Table 11: April/June, Europe and Medit. row, Init printed 25/30, 30 used to match the printed total 30/35/40/20 (125 d). Table 22: Zr lower bound of 0.5-1.0 m, p 0.30. Not climate-adjusted.',
 'fao56-kz-v1'),
('maize_grain:fao56-kz-v1', 'Кукуруза на зерно', 'Дәнді жүгері', 0.300, 1.200, 0.350, 30, 40, 50, 30, 1.000, 0.550,
 'FAO-56 (Allen et al. 1998). Table 12 (Maize, Field, grain): Kc ini 0.3 from the Cereals group row, Kc mid 1.20, Kc end 0.35 for harvest after field drying (range 0.60-0.35). Table 11: April, Spain and Calif. row 30/40/50/30 (150 d). Table 22: Zr lower bound of 1.0-1.7 m, p 0.55. Not climate-adjusted.',
 'fao56-kz-v1'),
('potato:fao56-kz-v1', 'Картофель', 'Картоп', 0.500, 1.150, 0.750, 25, 30, 45, 30, 0.400, 0.350,
 'FAO-56 (Allen et al. 1998). Table 12: Kc ini 0.5 from the Roots and Tubers group row, Kc mid 1.15, Kc end 0.75. Table 11: May, Continental Climate row 25/30/45/30 (130 d). Table 22: Zr lower bound of 0.4-0.6 m, p 0.35. Not climate-adjusted.',
 'fao56-kz-v1'),
('sugar_beet:fao56-kz-v1', 'Сахарная свёкла', 'Қант қызылшасы', 0.350, 1.200, 0.700, 50, 40, 50, 40, 0.700, 0.550,
 'FAO-56 (Allen et al. 1998). Table 12: Kc ini 0.35, Kc mid 1.20, Kc end 0.70. Table 11: April, Idaho USA row 50/40/50/40 (180 d). Table 22: Zr lower bound of 0.7-1.2 m, p 0.55. Not climate-adjusted.',
 'fao56-kz-v1'),
('cucumber:fao56-kz-v1', 'Огурец', 'Қияр', 0.600, 1.000, 0.750, 20, 30, 40, 15, 0.700, 0.500,
 'FAO-56 (Allen et al. 1998). Table 12 (Cucumber, Fresh Market): Kc ini 0.6, Kc mid 1.00, Kc end 0.75. Table 11 has no spring row: June/Aug, Arid Region row 20/30/40/15 (105 d). Table 22: Zr lower bound of 0.7-1.2 m, p 0.50. Not climate-adjusted.',
 'fao56-kz-v1');
COMMIT;
