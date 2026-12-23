# Error analysis — hard core

14 questions of the random 200 that every backbone's baseline answers wrongly (corrected gold, format-tolerant). For each, decide: **model error** (all models wrong; gold is right) or **residual annotation issue** (gold still wrong/ambiguous), with an E1-E4 category from Jin et al. (2026): E1 question/SQL logic mismatch, E2 SQL conflicts with schema/data, E3 domain knowledge, E4 ambiguous question or output format.

## q23 · california_schools · moderate
**Q:** List the names of schools with more than 30 difference in enrollements between K-12 and ages 5-17? Please also give the full street adress of the schools.
**Evidence:** Diffrence in enrollement = "Enrollment (K-12)" - "Enrollment (Ages 5-17)", school name = "School"
Gold (corrected):
```sql
SELECT T1.School, T1.Street FROM schools AS T1 INNER JOIN frpm AS T2 ON T1.CDSCode = T2.CDSCode WHERE T2."Enrollment (K-12)" - T2."Enrollment (Ages 5-17)" > 30 AND T1.School is not NULL
```
Gold result: `[('Alameda County Community', '313 West Winton Avenue'), ('California School for the Deaf-Fremont', '39350 Gallaudet Drive'), ('Alameda High', '2201 Encinal Avenue'), ('Encinal High', '210 Central Avenue')]` ... (1236 rows)

**GPT-4o** — `wrong_values`
```sql
SELECT `School Name`, `Street`
FROM frpm
JOIN schools ON frpm.CDSCode = schools.CDSCode
WHERE (`Enrollment (K-12)` - `Enrollment (Ages 5-17)`) > 30
```
→ `[('Alameda County Community', '313 West Winton Avenue'), ('California School for the Deaf-Fremont', '39350 Gallaudet Drive'), ('Alameda High', '2201 Encinal Avenue')] ... (1239 rows)`

**GPT-6.2 Sol** — `wrong_values`
```sql
SELECT s.School, s.Street, s.City, s.State, s.Zip
FROM schools AS s
JOIN frpm AS f ON s.CDSCode = f.CDSCode
WHERE f.`Enrollment (K-12)` - f.`Enrollment (Ages 5-17)` > 30;
```
→ `[('Alameda County Community', '313 West Winton Avenue', 'Hayward', 'CA', '94544-1136'), ('California School for the Deaf-Fremont', '39350 Gallaudet Drive', 'Fremont', 'CA', '94538-2308'), ('Alameda High', '2201 Encinal Avenue', 'Alameda', 'CA', '94501-4406')] ... (1239 rows)`

**Claude Haiku 5.5** — `wrong_values`
```sql
SELECT T2.School, T2.Street, T2.City, T2.State, T2.Zip FROM frpm AS T1 INNER JOIN schools AS T2 ON T1.CDSCode = T2.CDSCode WHERE T1.`Enrollment (K-12)` - T1.`Enrollment (Ages 5-17)` > 30
```
→ `[('Alameda County Community', '313 West Winton Avenue', 'Hayward', 'CA', '94544-1136'), ('California School for the Deaf-Fremont', '39350 Gallaudet Drive', 'Fremont', 'CA', '94538-2308'), ('Alameda High', '2201 Encinal Avenue', 'Alameda', 'CA', '94501-4406')] ... (1239 rows)`

**Claude Sonnet 5.5** — `wrong_values`
```sql
SELECT s.School, s.Street, s.City, s.Zip, s.State
FROM frpm f
JOIN schools s ON f.CDSCode = s.CDSCode
WHERE (f.`Enrollment (K-12)` - f.`Enrollment (Ages 5-17)`) > 30
```
→ `[('Alameda County Community', '313 West Winton Avenue', 'Hayward', '94544-1136', 'CA'), ('California School for the Deaf-Fremont', '39350 Gallaudet Drive', 'Fremont', '94538-2308', 'CA'), ('Alameda High', '2201 Encinal Avenue', 'Alameda', '94501-4406', 'CA')] ... (1239 rows)`

**Label:** 

## q352 · card_games · moderate
**Q:** Calculate the percentage of the cards availabe in Chinese Simplified.
**Evidence:** Chinese Simplified' is the language; percentage = Divide(Sum(id where language = 'Chinese Simplified'), Count(id)) *100
Gold (corrected):
```sql
SELECT CAST(COUNT(DISTINCT CASE WHEN T2.language = 'Chinese Simplified' THEN T1.id ELSE NULL END) AS REAL) * 100 / COUNT(DISTINCT T1.id) FROM cards AS T1 LEFT JOIN foreign_data AS T2 ON T1.uuid = T2.uuid
```
Gold result: `[(35.384182182957304,)]`

**GPT-4o** — `wrong_values`
```sql
SELECT (CAST(SUM(CASE WHEN `language` = 'Chinese Simplified' THEN 1 ELSE 0 END) AS REAL) / COUNT(*)) * 100 AS percentage
FROM `foreign_data`;
```
→ `[(8.772787168500694,)]`

**GPT-6.2 Sol** — `wrong_values`
```sql
SELECT 100.0 * COUNT(CASE WHEN language = 'Chinese Simplified' THEN id END)
       / NULLIF(COUNT(id), 0) AS percentage
FROM foreign_data;
```
→ `[(8.772787168500694,)]`

**Claude Haiku 5.5** — `wrong_values`
```sql
SELECT CAST(SUM(CASE WHEN language = 'Chinese Simplified' THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(id) FROM foreign_data;
```
→ `[(8.772787168500694,)]`

**Claude Sonnet 5.5** — `wrong_values`
```sql
SELECT CAST(SUM(CASE WHEN st.language = 'Chinese Simplified' THEN 1 ELSE 0 END) AS REAL) * 100.0 / COUNT(c.id) AS percentage
FROM cards AS c
INNER JOIN set_translations AS st ON st.setCode = c.setCode
```
→ `[(10.0,)]`

**Label:** 

## q416 · card_games · challenging
**Q:** What percentage of cards without power are in French?
**Evidence:** in French refers to language = 'French'; cards without power refers to power IS NULL OR power = '*'; percentage = DIVIDE(COUNT(language = 'French' and power is NULL or power = '*'), COUNT( power is NULL or power = '*'))*100
Gold (corrected):
```sql
SELECT CAST(COUNT(DISTINCT CASE WHEN T2.language = 'French' THEN T1.id ELSE NULL END) AS REAL) * 100 / COUNT(DISTINCT T1.id) FROM cards AS T1 LEFT JOIN foreign_data AS T2 ON T1.uuid = T2.uuid WHERE T1.power IS NULL OR T1.power = '*'
```
Gold result: `[(47.95671915756932,)]`

**GPT-4o** — `wrong_values`
```sql
SELECT (COUNT(CASE WHEN `foreign_data`.`language` = 'French' THEN 1 END) * 100.0 / COUNT(*)) AS percentage
FROM `cards`
JOIN `foreign_data` ON `cards`.`uuid` = `foreign_data`.`uuid`
WHERE `cards`.`power` IS NULL OR `cards`.`power` = '*'
```
→ `[(12.975290140452374,)]`

**GPT-6.2 Sol** — `exec_failure`
```sql
SELECT 100.0 * COUNT(CASE WHEN EXISTS (
    SELECT 1
    FROM foreign_data AS f
    WHERE f.uuid = c.uuid AND f.language = 'French'
) THEN 1 END) / NULLIF(COUNT(*), 0) AS percentage
FROM cards AS c
WHERE c.power IS NULL OR c.power = '*';
```
→ `timeout: query exceeded 30s`

**Claude Haiku 5.5** — `wrong_values`
```sql
SELECT CAST(SUM(CASE WHEN fd.language = 'French' THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(*) AS french_percentage FROM cards AS c LEFT JOIN foreign_data AS fd ON fd.uuid = c.uuid WHERE c.power IS NULL OR c.power = '*';
```
→ `[(11.58288545450303,)]`

**Claude Sonnet 5.5** — `wrong_values`
```sql
SELECT 100.0 * SUM(CASE WHEN fd.language = 'French' THEN 1 ELSE 0 END) / COUNT(*) AS percentage
FROM cards c
JOIN foreign_data fd ON fd.uuid = c.uuid
WHERE c.power IS NULL OR c.power = '*'
```
→ `[(12.975290140452374,)]`

**Label:** 

## q639 · codebase_community · challenging
**Q:** Based on posts posted by Community, calculate the percentage of posts that use the R language.
**Evidence:** DIVIDE(COUNT(PostId WHERE TagName = 'r')), (COUNT(PostId WHERE DisplayName = 'Community')) as percentage; R language refers to tagname = 'r'
Gold (corrected):
```sql
SELECT CAST(SUM(IIF(T3.TagName = 'r', 1, 0)) AS REAL) * 100 / COUNT(T1.Id) FROM users AS T1 INNER JOIN postHistory AS T2 ON T1.Id = T2.UserId INNER JOIN tags AS T3 ON T3.ExcerptPostId = T2.PostId WHERE T1.DisplayName = 'Community'
```
Gold result: `[(0.19569471624266144,)]`

**GPT-4o** — `wrong_values`
```sql
SELECT 
    (CAST(COUNT(DISTINCT p1.Id) AS FLOAT) / COUNT(DISTINCT p2.Id)) * 100 AS percentage
FROM 
    posts p1
JOIN 
    posts p2 ON p1.OwnerUserId = p2.OwnerUserId
JOIN 
    users u ON p1.OwnerUserId = u.Id
JOIN 
    tags t ON p1.Tags LIKE '%' || t.TagName || '%'
WHERE 
    u.DisplayName = 'Community' AND t.TagName = 'r'
```
→ `[(None,)]`

**GPT-6.2 Sol** — `wrong_values`
```sql
SELECT 100.0 * COUNT(CASE WHEN instr(p.Tags, '<r>') > 0 THEN 1 END)
       / NULLIF(COUNT(*), 0) AS percentage
FROM posts AS p
JOIN users AS u ON u.Id = p.OwnerUserId
WHERE u.DisplayName = 'Community';
```
→ `[(0.0,)]`

**Claude Haiku 5.5** — `wrong_values`
```sql
SELECT CAST(SUM(CASE WHEN p.Tags LIKE '%<r>%' THEN 1 ELSE 0 END) AS REAL) * 100.0 / COUNT(p.Id) AS percentage FROM posts AS p INNER JOIN users AS u ON p.OwnerUserId = u.Id WHERE u.DisplayName = 'Community'
```
→ `[(0.0,)]`

**Claude Sonnet 5.5** — `wrong_values`
```sql
SELECT 100.0 * SUM(CASE WHEN p.Tags LIKE '%<r>%' THEN 1 ELSE 0 END) / COUNT(p.Id) AS percentage
FROM posts AS p
INNER JOIN users AS u ON u.Id = p.OwnerUserId
WHERE u.DisplayName = 'Community'
```
→ `[(0.0,)]`

**Label:** 

## q726 · superhero · moderate
**Q:** Rank heroes published by Marvel Comics by their height in descending order.
**Evidence:** name refers to superhero_name; the tallest hero refers to MAX(height_cm); published by Marvel Comics refers to publisher_name = 'Marvel Comics'
Gold (corrected):
```sql
SELECT superhero_name FROM superhero AS s JOIN publisher AS p ON s.publisher_id = p.id WHERE p.publisher_name = 'Marvel Comics' AND s.height_cm IS NOT NULL AND s.height_cm != 0 ORDER BY s.height_cm DESC
```
Gold result: `[('Surtur',), ('Ymir',), ('Bloodwraith',), ('Utgard-Loki',)]` ... (327 rows)

**GPT-4o** — `wrong_values`
```sql
SELECT `superhero`.`superhero_name`, `superhero`.`height_cm`
FROM `superhero`
JOIN `publisher` ON `superhero`.`publisher_id` = `publisher`.`id`
WHERE `publisher`.`publisher_name` = 'Marvel Comics'
ORDER BY `superhero`.`height_cm` DESC
```
→ `[('Surtur', 30480), ('Ymir', 30480), ('Bloodwraith', 3050)] ... (387 rows)`

**GPT-6.2 Sol** — `wrong_values`
```sql
SELECT s.superhero_name, s.height_cm
FROM superhero AS s
JOIN publisher AS p ON p.id = s.publisher_id
WHERE p.publisher_name = 'Marvel Comics'
ORDER BY s.height_cm DESC;
```
→ `[('Surtur', 30480), ('Ymir', 30480), ('Bloodwraith', 3050)] ... (387 rows)`

**Claude Haiku 5.5** — `wrong_values`
```sql
SELECT s.superhero_name, s.height_cm FROM superhero AS s INNER JOIN publisher AS p ON s.publisher_id = p.id WHERE p.publisher_name = 'Marvel Comics' ORDER BY s.height_cm DESC
```
→ `[('Surtur', 30480), ('Ymir', 30480), ('Bloodwraith', 3050)] ... (387 rows)`

**Claude Sonnet 5.5** — `wrong_values`
```sql
SELECT s.superhero_name, s.height_cm, RANK() OVER (ORDER BY s.height_cm DESC) AS height_rank
FROM superhero s
JOIN publisher p ON s.publisher_id = p.id
WHERE p.publisher_name = 'Marvel Comics'
ORDER BY s.height_cm DESC
```
→ `[('Surtur', 30480, 1), ('Ymir', 30480, 1), ('Bloodwraith', 3050, 3)] ... (387 rows)`

**Label:** 

## q931 · formula_1 · moderate
**Q:** What was the fastest lap speed among all drivers in the 2009 Spanish Grand Prix?
**Evidence:** the fastest lap speed among all refers to max(fastestLapSpeed); Spanish Grand Prix refers to races.name = 'Spanish Grand Prix';
Gold (corrected):
```sql
SELECT T2.fastestLapSpeed FROM races AS T1 INNER JOIN results AS T2 ON T2.raceId = T1.raceId WHERE T1.name = 'Spanish Grand Prix' AND T1.year = 2009 AND T2.fastestLapSpeed IS NOT NULL ORDER BY T2.fastestLapSpeed DESC LIMIT 1
```
Gold result: `[('202.484',)]`

**GPT-4o** — `float_tolerance`
```sql
SELECT MAX(CAST(`fastestLapSpeed` AS REAL)) AS fastest_lap_speed
FROM `results`
JOIN `races` ON `results`.`raceId` = `races`.`raceId`
WHERE `races`.`year` = 2009 AND `races`.`name` = 'Spanish Grand Prix'
```
→ `[(202.484,)]`

**GPT-6.2 Sol** — `float_tolerance`
```sql
SELECT MAX(CAST(res.fastestLapSpeed AS REAL)) AS fastest_lap_speed
FROM results AS res
JOIN races AS r ON res.raceId = r.raceId
WHERE r.year = 2009
  AND r.name = 'Spanish Grand Prix';
```
→ `[(202.484,)]`

**Claude Haiku 5.5** — `float_tolerance`
```sql
SELECT MAX(CAST(r.fastestLapSpeed AS REAL)) AS fastest_lap_speed
FROM results r
JOIN races ra ON r.raceId = ra.raceId
WHERE ra.year = 2009 AND ra.name = 'Spanish Grand Prix';
```
→ `[(202.484,)]`

**Claude Sonnet 5.5** — `float_tolerance`
```sql
SELECT MAX(CAST(r.fastestLapSpeed AS REAL))
FROM results r
JOIN races ra ON r.raceId = ra.raceId
WHERE ra.name = 'Spanish Grand Prix' AND ra.year = 2009
```
→ `[(202.484,)]`

**Label:** 

## q1029 · european_football_2 · moderate
**Q:** What are the speed in which attacks are put together of the top 4 teams with the highest build Up Play Speed?
**Evidence:** speed in which attacks are put together refers to buildUpPlaySpeed;highest build up play speed refers to MAX(buildUpPlaySpeed)
Gold (corrected):
```sql
SELECT t1.buildUpPlaySpeed FROM Team_Attributes AS t1 INNER JOIN Team AS t2 ON t1.team_api_id = t2.team_api_id ORDER BY t1.buildUpPlaySpeed DESC LIMIT 4
```
Gold result: `[(80,), (78,), (78,), (77,)]`

**GPT-4o** — `column_projection`
```sql
SELECT `Team`.`team_long_name`, `Team_Attributes`.`buildUpPlaySpeed`
FROM `Team`
JOIN `Team_Attributes` ON `Team`.`team_api_id` = `Team_Attributes`.`team_api_id`
ORDER BY `Team_Attributes`.`buildUpPlaySpeed` DESC
LIMIT 4
```
→ `[('Carpi', 80), ('Hannover 96', 78), ('Udinese', 78)] ... (4 rows)`

**GPT-6.2 Sol** — `column_projection`
```sql
SELECT t.team_long_name, MAX(ta.buildUpPlaySpeed) AS build_up_play_speed
FROM Team AS t
JOIN Team_Attributes AS ta ON ta.team_api_id = t.team_api_id
WHERE ta.buildUpPlaySpeed IS NOT NULL
GROUP BY t.team_api_id, t.team_long_name
ORDER BY build_up_play_speed DESC, t.team_api_id
LIMIT 4;
```
→ `[('Carpi', 80), ('Udinese', 78), ('Hannover 96', 78)] ... (4 rows)`

**Claude Haiku 5.5** — `column_projection`
```sql
SELECT t.team_long_name, ta.buildUpPlaySpeed
FROM Team_Attributes AS ta
JOIN Team AS t ON ta.team_api_id = t.team_api_id
ORDER BY ta.buildUpPlaySpeed DESC
LIMIT 4;
```
→ `[('Carpi', 80), ('Hannover 96', 78), ('Udinese', 78)] ... (4 rows)`

**Claude Sonnet 5.5** — `column_projection`
```sql
SELECT t.team_long_name, ta.buildUpPlaySpeed
FROM Team_Attributes ta
JOIN Team t ON ta.team_api_id = t.team_api_id
ORDER BY ta.buildUpPlaySpeed DESC
LIMIT 4
```
→ `[('Carpi', 80), ('Hannover 96', 78), ('Udinese', 78)] ... (4 rows)`

**Label:** 

## q1115 · european_football_2 · challenging
**Q:** What percentage is Landon Donovan's overall rating higher than Jordan Bowery on 2013/7/12?
**Evidence:** Landon Donovan's refers to player_name = 'Landon Donovan'; Jordan Bowery refers to player_name = 'Jordan Bowery'; percentage refers to DIVIDE(SUBTRACT(player_name = 'Landon Donovan' overall_rating; player_name = 'Jordan Bowery' overall_rating), player_name = 'Landon Donovan' overall_rating)*100
Gold (corrected):
```sql
SELECT (SUM(CASE WHEN t1.player_name = 'Landon Donovan' THEN t2.overall_rating ELSE 0 END) * 1.0 - 
SUM(CASE WHEN t1.player_name = 'Jordan Bowery' THEN t2.overall_rating ELSE 0 END)) * 100 / 
SUM(CASE WHEN t1.player_name = 'Jordan Bowery' THEN t2.overall_rating ELSE 0 END) LvsJ_percent 
FROM Player AS t1 INNER JOIN Player_Attributes AS t2 ON t1.player_fifa_api_id = t2.player_fifa_api_id WHERE SUBSTR(t2.date, 1, 10) = '2013-07-12'
```
Gold result: `[(33.898305084745765,)]`

**GPT-4o** — `empty`
```sql
SELECT 
    ((ld.overall_rating - jb.overall_rating) * 100.0 / ld.overall_rating) AS percentage
FROM 
    Player_Attributes ld
JOIN 
    Player ld_player ON ld.player_api_id = ld_player.player_api_id
JOIN 
    Player_Attributes jb ON jb.player_api_id = (SELECT player_api_id FROM Player WHERE player_name = 'Jordan Bowery')
JOIN 
    Player jb_player ON jb.player_api_id = jb_player.player_api_id
WHERE 
    ld_player.player_name = 'Landon Donovan' 
    AND ld.date = '2013-07-12'
    AND jb.date = '2013-07-12';
```
→ `[]`

**GPT-6.2 Sol** — `wrong_values`
```sql
SELECT 100.0 * (lda.overall_rating - jba.overall_rating) / NULLIF(lda.overall_rating, 0) AS percentage
FROM Player AS ld
JOIN Player_Attributes AS lda ON lda.player_api_id = ld.player_api_id
JOIN Player_Attributes AS jba ON DATE(jba.date) = DATE(lda.date)
JOIN Player AS jb ON jb.player_api_id = jba.player_api_id
WHERE ld.player_name = 'Landon Donovan'
  AND jb.player_name = 'Jordan Bowery'
  AND DATE(lda.date) = '2013-07-12';
```
→ `[(25.31645569620253,)]`

**Claude Haiku 5.5** — `wrong_values`
```sql
SELECT (SUM(CASE WHEN p.player_name = 'Landon Donovan' THEN pa.overall_rating END) - SUM(CASE WHEN p.player_name = 'Jordan Bowery' THEN pa.overall_rating END)) * 100.0 / SUM(CASE WHEN p.player_name = 'Landon Donovan' THEN pa.overall_rating END) AS percentage FROM Player_Attributes pa JOIN Player p ON pa.player_api_id = p.player_api_id WHERE substr(pa.date, 1, 10) = '2013-07-12' AND p.player_name IN ('Landon Donovan', 'Jordan Bowery');
```
→ `[(25.31645569620253,)]`

**Claude Sonnet 5.5** — `wrong_values`
```sql
SELECT (CAST(ld.overall_rating AS REAL) - jb.overall_rating) / ld.overall_rating * 100
FROM (
  SELECT pa.overall_rating
  FROM Player_Attributes pa
  JOIN Player p ON p.player_api_id = pa.player_api_id
  WHERE p.player_name = 'Landon Donovan' AND SUBSTR(pa.date, 1, 10) = '2013-07-12'
) ld
CROSS JOIN (
  SELECT pa.overall_rating
  FROM Player_Attributes pa
  JOIN Player p ON p.player_api_id = pa.player_api_id
  WHERE p.player_name = 'Jordan Bowery' AND SUBSTR(pa.date, 1, 10) = '2013-07-12'
) jb
```
→ `[(25.31645569620253,)]`

**Label:** 

## q1175 · thrombosis_prediction · moderate
**Q:** How old was the patient who had the highest hemoglobin count at the time of the examination, and what is the doctor's diagnosis?
**Evidence:** How old the patient refers to SUBTRACT(year("Examination Date"), year(Birthday)); the highest hemoglobin count refers to MAX(HGB)
Gold (corrected):
```sql
SELECT STRFTIME('%Y', T2.Date) - STRFTIME('%Y', T1.Birthday), T1.Diagnosis FROM Patient AS T1 INNER JOIN Laboratory AS T2 ON T1.ID = T2.ID ORDER BY T2.HGB DESC LIMIT 1
```
Gold result: `[(28, 'SLE')]`

**GPT-4o** — `exec_failure`
```sql
SELECT 
    (strftime('%Y', `Examination Date`) - strftime('%Y', `Birthday`)) AS Age,
    `Diagnosis`
FROM 
    Examination
JOIN 
    Laboratory ON Examination.ID = Laboratory.ID
JOIN 
    Patient ON Examination.ID = Patient.ID
WHERE 
    Laboratory.HGB = (SELECT MAX(HGB) FROM Laboratory)
LIMIT 1;
```
→ `ambiguous column name: Diagnosis`

**GPT-6.2 Sol** — `empty`
```sql
SELECT DISTINCT
    CAST(strftime('%Y', e.`Examination Date`) AS INTEGER)
    - CAST(strftime('%Y', p.Birthday) AS INTEGER) AS Age,
    e.Diagnosis
FROM Examination AS e
JOIN Patient AS p ON p.ID = e.ID
JOIN Laboratory AS l ON l.ID = e.ID
WHERE l.HGB = (SELECT MAX(HGB) FROM Laboratory);
```
→ `[]`

**Claude Haiku 5.5** — `empty`
```sql
SELECT CAST(strftime('%Y', e.`Examination Date`) AS INTEGER) - CAST(strftime('%Y', p.Birthday) AS INTEGER) AS age, e.Diagnosis FROM Laboratory l JOIN Examination e ON e.ID = l.ID JOIN Patient p ON p.ID = l.ID WHERE l.HGB = (SELECT MAX(HGB) FROM Laboratory)
```
→ `[]`

**Claude Sonnet 5.5** — `wrong_values`
```sql
SELECT CAST(STRFTIME('%Y', E.`Examination Date`) AS INTEGER) - CAST(STRFTIME('%Y', P.Birthday) AS INTEGER) AS age, P.Diagnosis
FROM Patient AS P
JOIN Laboratory AS L ON P.ID = L.ID
JOIN Examination AS E ON E.ID = P.ID
ORDER BY L.HGB DESC
LIMIT 1
```
→ `[(23, 'SJS')]`

**Label:** 

## q1189 · thrombosis_prediction · challenging
**Q:** What number of patients with a degree of thrombosis level 2 and ANA pattern of only S, have a level of anti-Cardiolip in antibody (IgM) 20% higher than average?
**Evidence:** thrombosis level 2 refers to Thrombosis = 2; ANA pattern of only S refers to ANA = 'S'; average anti-Cardiolip in antibody (IgM) refers to AVG("aCL IgM"); calculation = MULTIPLY(AVG + AVG, 0.2)
Gold (corrected):
```sql
SELECT COUNT(*) FROM Examination WHERE Thrombosis = 2 AND "ANA Pattern" = 'S' AND "aCL IgM" > (SELECT AVG("aCL IgM") * 1.2 FROM Examination WHERE Thrombosis = 2 AND "ANA Pattern" = 'S')
```
Gold result: `[(3,)]`

**GPT-4o** — `wrong_values`
```sql
SELECT COUNT(DISTINCT e.ID)
FROM Examination e
JOIN Patient p ON e.ID = p.ID
WHERE e.Thrombosis = 2
  AND e.`ANA Pattern` = 'S'
  AND e.`aCL IgM` > (
    SELECT AVG(`aCL IgM`) * 1.2
    FROM Examination
  )
```
→ `[(0,)]`

**GPT-6.2 Sol** — `wrong_values`
```sql
SELECT COUNT(DISTINCT ID)
FROM Examination
WHERE Thrombosis = 2
  AND `ANA Pattern` = 'S'
  AND `aCL IgM` > 1.2 * (SELECT AVG(`aCL IgM`) FROM Examination);
```
→ `[(0,)]`

**Claude Haiku 5.5** — `wrong_values`
```sql
SELECT COUNT(DISTINCT e.ID)
FROM Examination AS e
WHERE e.Thrombosis = 2
  AND e.`ANA Pattern` = 'S'
  AND e.`aCL IgM` > (SELECT AVG(`aCL IgM`) FROM Examination) * 1.2
```
→ `[(0,)]`

**Claude Sonnet 5.5** — `wrong_values`
```sql
SELECT COUNT(DISTINCT ID) FROM Examination WHERE Thrombosis = 2 AND `ANA Pattern` = 'S' AND `aCL IgM` > (SELECT AVG(`aCL IgM`) * 1.2 FROM Examination)
```
→ `[(0,)]`

**Label:** 

## q1243 · thrombosis_prediction · challenging
**Q:** For all patients who are older than 55 years old, what is the percentage of those with abnormal prothrombin time (PT) that are female?
**Evidence:** older than 55 years old = SUBTRACT(year(current_timestamp), year(Birthday)) > 55; abnormal prothrombin time (PT) refers to PT > = 14; percentage = DIVIDE(SUM(PT > = 14 AND SEX = 'F'), SUM(PT > = 14)) * 100; female refers to sex = 'F';
Gold (corrected):
```sql
SELECT CAST(COUNT(DISTINCT CASE WHEN T2.PT >= 14 AND T1.SEX = 'F' THEN T1.ID END) AS REAL) * 100 / COUNT(DISTINCT CASE WHEN T2.PT >= 14 THEN T1.ID END) FROM Patient AS T1 INNER JOIN Laboratory AS T2 ON T1.ID = T2.ID WHERE STRFTIME('%Y', CURRENT_TIMESTAMP) - STRFTIME('%Y', T1.Birthday) > 55
```
Gold result: `[(72.72727272727273,)]`

**GPT-4o** — `wrong_values`
```sql
SELECT (CAST(SUM(CASE WHEN `Patient`.`SEX` = 'F' THEN 1 ELSE 0 END) AS FLOAT) / COUNT(*)) * 100 AS percentage
FROM `Patient`
JOIN `Laboratory` ON `Patient`.`ID` = `Laboratory`.`ID`
WHERE (strftime('%Y', 'now') - strftime('%Y', `Patient`.`Birthday`)) > 55
AND `Laboratory`.`PT` >= 14
```
→ `[(78.3625730994152,)]`

**GPT-6.2 Sol** — `wrong_values`
```sql
SELECT 100.0 * SUM(CASE WHEN p.SEX = 'F' THEN 1 ELSE 0 END) / COUNT(*)
FROM Patient AS p
JOIN Laboratory AS l ON l.ID = p.ID
WHERE CAST(strftime('%Y', 'now') AS INTEGER) - CAST(strftime('%Y', p.Birthday) AS INTEGER) > 55
  AND l.PT >= 14;
```
→ `[(78.3625730994152,)]`

**Claude Haiku 5.5** — `wrong_values`
```sql
SELECT CAST(SUM(CASE WHEN p.SEX = 'F' THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(*)
FROM Patient p
INNER JOIN Laboratory l ON p.ID = l.ID
WHERE CAST(strftime('%Y', 'now') AS INTEGER) - CAST(strftime('%Y', p.Birthday) AS INTEGER) > 55
  AND l.PT >= 14;
```
→ `[(78.3625730994152,)]`

**Claude Sonnet 5.5** — `wrong_values`
```sql
SELECT CAST(SUM(CASE WHEN P.SEX = 'F' THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(*)
FROM Patient AS P
JOIN Laboratory AS L ON P.ID = L.ID
WHERE L.PT >= 14
AND (CAST(strftime('%Y', 'now') AS INTEGER) - CAST(strftime('%Y', P.Birthday) AS INTEGER)) > 55
```
→ `[(78.3625730994152,)]`

**Label:** 

## q1376 · student_club · moderate
**Q:** Among all the closed events, which event has the highest spend-to-budget ratio?
**Evidence:** closed events refers to event_name where status = 'Closed'; highest spend-to budget ratio refers to MAX(DIVIDE(spent, amount))
Gold (corrected):
```sql
SELECT e.event_name FROM event AS e JOIN budget AS b ON e.event_id = b.link_to_event WHERE e.status = 'Closed' GROUP BY e.event_id, e.event_name HAVING SUM(b.amount) > 0 AND SUM(b.spent) / SUM(b.amount) = ( SELECT MAX(ratio) FROM ( SELECT SUM(b2.spent) * 1.0 / SUM(b2.amount) AS ratio FROM budget AS b2 JOIN event AS e2 ON b2.link_to_event = e2.event_id WHERE e2.status = 'Closed' GROUP BY e2.event_id HAVING SUM(b2.amount) > 0 ) )
```
Gold result: `[('Officers meeting - November',), ('Officers meeting - September',), ('Officers meeting - October',)]`

**GPT-4o** — `wrong_values`
```sql
SELECT `event`.`event_name`
FROM `budget`
JOIN `event` ON `budget`.`link_to_event` = `event`.`event_id`
WHERE `event`.`status` = 'Closed'
ORDER BY (`budget`.`spent` / `budget`.`amount`) DESC
LIMIT 1
```
→ `[('September Speaker',)]`

**GPT-6.2 Sol** — `wrong_values`
```sql
SELECT e.event_name
FROM event AS e
JOIN budget AS b ON b.link_to_event = e.event_id
WHERE e.status = 'Closed'
GROUP BY e.event_id, e.event_name
HAVING MAX(b.spent * 1.0 / NULLIF(b.amount, 0)) IS NOT NULL
ORDER BY MAX(b.spent * 1.0 / NULLIF(b.amount, 0)) DESC
LIMIT 1;
```
→ `[('September Speaker',)]`

**Claude Haiku 5.5** — `wrong_values`
```sql
SELECT e.event_name
FROM budget AS b
INNER JOIN event AS e ON b.link_to_event = e.event_id
WHERE e.status = 'Closed'
ORDER BY CAST(b.spent AS REAL) / b.amount DESC
LIMIT 1
```
→ `[('September Speaker',)]`

**Claude Sonnet 5.5** — `wrong_values`
```sql
SELECT e.event_name
FROM event e
JOIN budget b ON b.link_to_event = e.event_id
WHERE e.status = 'Closed'
ORDER BY CAST(b.spent AS REAL) / b.amount DESC
LIMIT 1
```
→ `[('September Speaker',)]`

**Label:** 

## q1387 · student_club · moderate
**Q:** Which student has been entrusted to manage the budget for the Yearly Kickoff?
**Evidence:** name of students means the full name; full name refers to first_name, last_name;'Yearly Kickoff' is an event name;
Gold (corrected):
```sql
SELECT T4.first_name, T4.last_name FROM event AS T1 INNER JOIN budget AS T2 ON T1.event_id = T2.link_to_event INNER JOIN expense AS T3 ON T2.budget_id = T3.link_to_budget INNER JOIN member AS T4 ON T3.link_to_member = T4.member_id WHERE T1.event_name = 'Yearly Kickoff' AND T4.position = 'Treasurer';
```
Gold result: `[('Elijah', 'Allen'), ('Elijah', 'Allen')]`

**GPT-4o** — `wrong_values`
```sql
SELECT `member`.`first_name` || ' ' || `member`.`last_name` AS full_name
FROM `budget`
JOIN `event` ON `budget`.`link_to_event` = `event`.`event_id`
JOIN `expense` ON `budget`.`budget_id` = `expense`.`link_to_budget`
JOIN `member` ON `expense`.`link_to_member` = `member`.`member_id`
WHERE `event`.`event_name` = 'Yearly Kickoff'
```
→ `[('Sacha Harrison',), ('Elijah Allen',), ('Elijah Allen',)] ... (4 rows)`

**GPT-6.2 Sol** — `row_superset`
```sql
SELECT DISTINCT m.first_name, m.last_name
FROM event AS e
JOIN budget AS b ON b.link_to_event = e.event_id
JOIN expense AS x ON x.link_to_budget = b.budget_id
JOIN member AS m ON m.member_id = x.link_to_member
WHERE e.event_name = 'Yearly Kickoff';
```
→ `[('Sacha', 'Harrison'), ('Elijah', 'Allen')]`

**Claude Haiku 5.5** — `row_superset`
```sql
SELECT DISTINCT m.first_name, m.last_name
FROM event e
JOIN budget b ON b.link_to_event = e.event_id
JOIN expense x ON x.link_to_budget = b.budget_id
JOIN member m ON m.member_id = x.link_to_member
WHERE e.event_name = 'Yearly Kickoff';
```
→ `[('Sacha', 'Harrison'), ('Elijah', 'Allen')]`

**Claude Sonnet 5.5** — `row_superset`
```sql
SELECT DISTINCT m.first_name, m.last_name
FROM event e
JOIN budget b ON e.event_id = b.link_to_event
JOIN expense x ON b.budget_id = x.link_to_budget
JOIN member m ON x.link_to_member = m.member_id
WHERE e.event_name = 'Yearly Kickoff'
```
→ `[('Sacha', 'Harrison'), ('Elijah', 'Allen')]`

**Label:** 

## q1531 · debit_card_specializing · moderate
**Q:** Who is the top spending customer and how much is the average price per single item purchased by this customer? What currency was being used?
**Evidence:** average price per single item = Total(price) / Total(amount)
Gold (corrected):
```sql
SELECT c.CustomerID, SUM(t.Price * t.Amount) / SUM(t.Amount) AS average_price_per_item, c.Currency FROM transactions_1k AS t JOIN customers AS c ON t.CustomerID = c.CustomerID WHERE t.CustomerID = ( SELECT CustomerID FROM transactions_1k GROUP BY CustomerID ORDER BY SUM(Amount * Price) DESC LIMIT 1 ) GROUP BY c.CustomerID, c.Currency;
```
Gold result: `[(13665, 5762.49, 'CZK')]`

**GPT-4o** — `wrong_values`
```sql
SELECT c.CustomerID, c.Currency, SUM(t.Price) AS TotalSpent, SUM(t.Price) / SUM(t.Amount) AS AvgPricePerItem
FROM transactions_1k t
JOIN customers c ON t.CustomerID = c.CustomerID
GROUP BY c.CustomerID, c.Currency
ORDER BY TotalSpent DESC
LIMIT 1;
```
→ `[(19182, 'CZK', 8618.54, 24.277577464788735)]`

**GPT-6.2 Sol** — `wrong_values`
```sql
SELECT
    t.CustomerID,
    TOTAL(t.Price) / NULLIF(TOTAL(t.Amount), 0) AS AveragePricePerItem,
    c.Currency
FROM transactions_1k AS t
JOIN customers AS c ON c.CustomerID = t.CustomerID
GROUP BY t.CustomerID, c.Currency
ORDER BY TOTAL(t.Price) DESC, t.CustomerID
LIMIT 1;
```
→ `[(19182, 24.277577464788735, 'CZK')]`

**Claude Haiku 5.5** — `wrong_values`
```sql
SELECT t.CustomerID, c.Currency, SUM(t.Price) AS total_spent, SUM(t.Price) * 1.0 / SUM(t.Amount) AS avg_price_per_item FROM transactions_1k t JOIN customers c ON t.CustomerID = c.CustomerID GROUP BY t.CustomerID, c.Currency ORDER BY total_spent DESC LIMIT 1;
```
→ `[(19182, 'CZK', 8618.54, 24.277577464788735)]`

**Claude Sonnet 5.5** — `wrong_values`
```sql
SELECT t.CustomerID, SUM(t.Price) / SUM(t.Amount) AS AvgPricePerItem, c.Currency
FROM transactions_1k t
JOIN customers c ON t.CustomerID = c.CustomerID
WHERE t.CustomerID = (
    SELECT CustomerID
    FROM transactions_1k
    GROUP BY CustomerID
    ORDER BY SUM(Price) DESC
    LIMIT 1
)
GROUP BY t.CustomerID, c.Currency
```
→ `[(19182, 24.277577464788735, 'CZK')]`

**Label:** 
