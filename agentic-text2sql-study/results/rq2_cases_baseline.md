# RQ2 cases: `baseline` right under ORIGINAL gold, wrong under CORRECTED gold
16 cases (reverse direction: 10). Baseline on the same 16: right under original in 16, under corrected in 0.

## q1529 — debit_card_specializing (moderate)
**Question:** What is the amount spent by customer "38508" at the gas stations? How much had the customer spent in August 2012?
**Evidence:** August 2012 refers to the Date value = '201208'

Original gold:
```sql
SELECT SUM(T1.Price), SUM(IIF(T1.Date LIKE '2012-08%', T1.Price, 0)) FROM transactions_1k AS T1 INNER JOIN gasstations AS T2 ON T1.GasStationID = T2.GasStationID WHERE T1.CustomerID = '38508'
```
Corrected gold:
```sql
SELECT SUM(Amount * Price) AS total_spent, SUM(CASE WHEN Date LIKE '2012-08%' THEN Amount * Price ELSE 0 END) AS august_2012_spent FROM transactions_1k WHERE CustomerID = 38508
```
`baseline` (attempts 1):
```sql
SELECT 
    SUM(t1.`Price`) AS TotalSpent,
    SUM(CASE WHEN strftime('%Y%m', t1.`Date`) = '201208' THEN t1.`Price` ELSE 0 END) AS SpentInAugust2012
FROM 
    `transactions_1k` t1
WHERE 
    t1.`CustomerID` = 38508;
```
baseline (orig ✓, corr ✗):
```sql
SELECT 
    SUM(t1.`Price`) AS TotalSpent,
    SUM(CASE WHEN strftime('%Y%m', t1.`Date`) = '201208' THEN t1.`Price` ELSE 0 END) AS SpentInAugust2012
FROM 
    `transactions_1k` t1
WHERE 
    t1.`CustomerID` = 38508;
```
**Label (fill in):** 

## q1376 — student_club (moderate)
**Question:** Among all the closed events, which event has the highest spend-to-budget ratio?
**Evidence:** closed events refers to event_name where status = 'Closed'; highest spend-to budget ratio refers to MAX(DIVIDE(spent, amount))

Original gold:
```sql
SELECT T2.event_name FROM budget AS T1 INNER JOIN event AS T2 ON T1.link_to_event = T2.event_id WHERE T2.status = 'Closed' ORDER BY T1.spent / T1.amount DESC LIMIT 1
```
Corrected gold:
```sql
SELECT e.event_name FROM event AS e JOIN budget AS b ON e.event_id = b.link_to_event WHERE e.status = 'Closed' GROUP BY e.event_id, e.event_name HAVING SUM(b.amount) > 0 AND SUM(b.spent) / SUM(b.amount) = ( SELECT MAX(ratio) FROM ( SELECT SUM(b2.spent) * 1.0 / SUM(b2.amount) AS ratio FROM budget AS b2 JOIN event AS e2 ON b2.link_to_event = e2.event_id WHERE e2.status = 'Closed' GROUP BY e2.event_id HAVING SUM(b2.amount) > 0 ) )
```
`baseline` (attempts 1):
```sql
SELECT `event`.`event_name`
FROM `budget`
JOIN `event` ON `budget`.`link_to_event` = `event`.`event_id`
WHERE `event`.`status` = 'Closed'
ORDER BY (`budget`.`spent` / `budget`.`amount`) DESC
LIMIT 1
```
baseline (orig ✓, corr ✗):
```sql
SELECT `event`.`event_name`
FROM `budget`
JOIN `event` ON `budget`.`link_to_event` = `event`.`event_id`
WHERE `event`.`status` = 'Closed'
ORDER BY (`budget`.`spent` / `budget`.`amount`) DESC
LIMIT 1
```
**Label (fill in):** 

## q1422 — student_club (simple)
**Question:** State the category of events were held at MU 215.
**Evidence:** 'MU 215' is the location of event; 

Original gold:
```sql
SELECT DISTINCT T2.category FROM event AS T1 INNER JOIN budget AS T2 ON T1.event_id = T2.link_to_event WHERE T1.location = 'MU 215'
```
Corrected gold:
```sql
SELECT `type`
FROM `event`
WHERE `location` = 'MU 215';
```
`baseline` (attempts 1):
```sql
SELECT DISTINCT `category`
FROM `event`
JOIN `budget` ON `event`.`event_id` = `budget`.`link_to_event`
WHERE `event`.`location` = 'MU 215'
```
baseline (orig ✓, corr ✗):
```sql
SELECT DISTINCT `category`
FROM `event`
JOIN `budget` ON `event`.`event_id` = `budget`.`link_to_event`
WHERE `event`.`location` = 'MU 215'
```
**Label (fill in):** 

## q736 — superhero (moderate)
**Question:** Who is the dumbest superhero?
**Evidence:** the dumbest superhero refers to MIN(attribute_value) where attribute_name = 'Intelligence'

Original gold:
```sql
SELECT T1.superhero_name FROM superhero AS T1 INNER JOIN hero_attribute AS T2 ON T1.id = T2.hero_id INNER JOIN attribute AS T3 ON T2.attribute_id = T3.id WHERE T3.attribute_name = 'Intelligence' ORDER BY T2.attribute_value LIMIT 1
```
Corrected gold:
```sql
SELECT s.superhero_name FROM superhero AS s JOIN hero_attribute AS ha ON s.id = ha.hero_id JOIN attribute AS a ON ha.attribute_id = a.id WHERE a.attribute_name = 'Intelligence' AND ha.attribute_value = ( SELECT MIN(attribute_value) FROM hero_attribute WHERE attribute_id = ( SELECT id FROM attribute WHERE attribute_name = 'Intelligence' ) )
```
`baseline` (attempts 1):
```sql
SELECT `superhero`.`superhero_name`
FROM `superhero`
JOIN `hero_attribute` ON `superhero`.`id` = `hero_attribute`.`hero_id`
JOIN `attribute` ON `hero_attribute`.`attribute_id` = `attribute`.`id`
WHERE `attribute`.`attribute_name` = 'Intelligence'
ORDER BY `hero_attribute`.`attribute_value` ASC
LIMIT 1
```
baseline (orig ✓, corr ✗):
```sql
SELECT `superhero`.`superhero_name`
FROM `superhero`
JOIN `hero_attribute` ON `superhero`.`id` = `hero_attribute`.`hero_id`
JOIN `attribute` ON `hero_attribute`.`attribute_id` = `attribute`.`id`
WHERE `attribute`.`attribute_name` = 'Intelligence'
ORDER BY `hero_attribute`.`attribute_value` ASC
LIMIT 1
```
**Label (fill in):** 

## q744 — superhero (challenging)
**Question:** Between DC and Marvel Comics, which publisher has published more superheroes? Find the difference in the number of superheroes they have published.
**Evidence:** DC refers to publisher_name = 'DC Comics'; Marvel Comics refers to publisher_name = 'Marvel Comics'; calculation = SUBTRACT(SUM(publisher_name = 'Marvel Comics'), SUM(publisher_name = 'DC Comics'))

Original gold:
```sql
SELECT SUM(CASE WHEN T2.publisher_name = 'Marvel Comics' THEN 1 ELSE 0 END) - SUM(CASE WHEN T2.publisher_name = 'DC Comics' THEN 1 ELSE 0 END) FROM superhero AS T1 INNER JOIN publisher AS T2 ON T1.publisher_id = T2.id
```
Corrected gold:
```sql
SELECT CASE WHEN marvel_cnt > dc_cnt THEN 'Marvel Comics' ELSE 'DC Comics' END AS publisher_with_more_superheroes,
       marvel_cnt - dc_cnt AS difference
FROM (
    SELECT SUM(CASE WHEN p.`publisher_name`='Marvel Comics' THEN 1 END) AS marvel_cnt,
           SUM(CASE WHEN p.`publisher_name`='DC Comics' THEN 1 END)    AS dc_cnt
    FROM `superhero` s
    JOIN `publisher` p ON s.`publisher_id` = p.`id`
) t;
```
`baseline` (attempts 1):
```sql
SELECT 
    ABS(SUM(CASE WHEN `publisher_name` = 'Marvel Comics' THEN 1 ELSE 0 END) - 
        SUM(CASE WHEN `publisher_name` = 'DC Comics' THEN 1 ELSE 0 END)) AS difference
FROM 
    `superhero`
JOIN 
    `publisher` ON `superhero`.`publisher_id` = `publisher`.`id`
WHERE 
    `publisher_name` IN ('Marvel Comics', 'DC Comics');
```
baseline (orig ✓, corr ✗):
```sql
SELECT 
    ABS(SUM(CASE WHEN `publisher_name` = 'Marvel Comics' THEN 1 ELSE 0 END) - 
        SUM(CASE WHEN `publisher_name` = 'DC Comics' THEN 1 ELSE 0 END)) AS difference
FROM 
    `superhero`
JOIN 
    `publisher` ON `superhero`.`publisher_id` = `publisher`.`id`
WHERE 
    `publisher_name` IN ('Marvel Comics', 'DC Comics');
```
**Label (fill in):** 

## q750 — superhero (simple)
**Question:** What is the average weight of all female superheroes?
**Evidence:** female refers to gender = 'Female'; average weight refers to AVG(weight_kg)

Original gold:
```sql
SELECT AVG(T1.weight_kg) FROM superhero AS T1 INNER JOIN gender AS T2 ON T1.gender_id = T2.id WHERE T2.gender = 'Female'
```
Corrected gold:
```sql
SELECT AVG(weight_kg) FROM superhero s JOIN gender g ON s.gender_id = g.id WHERE g.gender = 'Female' AND weight_kg > 0;
```
`baseline` (attempts 1):
```sql
SELECT AVG(`weight_kg`) AS average_weight
FROM `superhero`
JOIN `gender` ON `superhero`.`gender_id` = `gender`.`id`
WHERE `gender`.`gender` = 'Female'
```
baseline (orig ✓, corr ✗):
```sql
SELECT AVG(`weight_kg`) AS average_weight
FROM `superhero`
JOIN `gender` ON `superhero`.`gender_id` = `gender`.`id`
WHERE `gender`.`gender` = 'Female'
```
**Label (fill in):** 

## q773 — superhero (challenging)
**Question:** Which superhero has the same eyes, hair and skin colour? Indicate the publisher of the superhero.
**Evidence:** which superhero refers to superhero_name; the same eyes, hair and skin colour refers to hair_colour_id = skin_colour_id AND hair_colour_id = eye_colour_id; publisher refers to publisher_name;

Original gold:
```sql
SELECT T1.superhero_name, T2.publisher_name FROM superhero AS T1 INNER JOIN publisher AS T2 ON T1.publisher_id = T2.id WHERE T1.eye_colour_id = T1.hair_colour_id AND T1.eye_colour_id = T1.skin_colour_id
```
Corrected gold:
```sql
SELECT T1.superhero_name, T2.publisher_name FROM superhero AS T1 LEFT JOIN publisher AS T2 ON T1.publisher_id = T2.id WHERE T1.eye_colour_id = T1.hair_colour_id AND T1.eye_colour_id = T1.skin_colour_id
```
`baseline` (attempts 1):
```sql
SELECT `superhero`.`superhero_name`, `publisher`.`publisher_name`
FROM `superhero`
JOIN `publisher` ON `superhero`.`publisher_id` = `publisher`.`id`
WHERE `superhero`.`eye_colour_id` = `superhero`.`hair_colour_id`
  AND `superhero`.`hair_colour_id` = `superhero`.`skin_colour_id`;
```
baseline (orig ✓, corr ✗):
```sql
SELECT `superhero`.`superhero_name`, `publisher`.`publisher_name`
FROM `superhero`
JOIN `publisher` ON `superhero`.`publisher_id` = `publisher`.`id`
WHERE `superhero`.`eye_colour_id` = `superhero`.`hair_colour_id`
  AND `superhero`.`hair_colour_id` = `superhero`.`skin_colour_id`;
```
**Label (fill in):** 

## q794 — superhero (moderate)
**Question:** Which hero was the fastest?
**Evidence:** which hero refers to superhero_name; fastest refers to MAX(attribute_value) WHERE attribute_name = 'Speed';

Original gold:
```sql
SELECT T1.superhero_name FROM superhero AS T1 INNER JOIN hero_attribute AS T2 ON T1.id = T2.hero_id INNER JOIN attribute AS T3 ON T2.attribute_id = T3.id WHERE T3.attribute_name = 'Speed' ORDER BY T2.attribute_value DESC LIMIT 1
```
Corrected gold:
```sql
SELECT s.superhero_name FROM superhero AS s JOIN hero_attribute AS ha ON s.id = ha.hero_id JOIN attribute AS a ON ha.attribute_id = a.id WHERE a.attribute_name = 'Speed' AND ha.attribute_value = ( SELECT MAX(ha2.attribute_value) FROM hero_attribute AS ha2 JOIN attribute AS a2 ON ha2.attribute_id = a2.id WHERE a2.attribute_name = 'Speed' )
```
`baseline` (attempts 1):
```sql
SELECT `superhero`.`superhero_name`
FROM `superhero`
JOIN `hero_attribute` ON `superhero`.`id` = `hero_attribute`.`hero_id`
JOIN `attribute` ON `hero_attribute`.`attribute_id` = `attribute`.`id`
WHERE `attribute`.`attribute_name` = 'Speed'
ORDER BY `hero_attribute`.`attribute_value` DESC
LIMIT 1;
```
baseline (orig ✓, corr ✗):
```sql
SELECT `superhero`.`superhero_name`
FROM `superhero`
JOIN `hero_attribute` ON `superhero`.`id` = `hero_attribute`.`hero_id`
JOIN `attribute` ON `hero_attribute`.`attribute_id` = `attribute`.`id`
WHERE `attribute`.`attribute_name` = 'Speed'
ORDER BY `hero_attribute`.`attribute_value` DESC
LIMIT 1;
```
**Label (fill in):** 

## q829 — superhero (challenging)
**Question:** Which publisher created more superheroes: DC or Marvel Comics? Find the difference in the number of superheroes.
**Evidence:** DC refers to publisher_name = 'DC Comics'; Marvel Comics refers to publisher_name = 'Marvel Comics'; difference = SUBTRACT(SUM(publisher_name = 'DC Comics'), SUM(publisher_name = 'Marvel Comics'));

Original gold:
```sql
SELECT SUM(CASE WHEN T2.publisher_name = 'DC Comics' THEN 1 ELSE 0 END) - SUM(CASE WHEN T2.publisher_name = 'Marvel Comics' THEN 1 ELSE 0 END) FROM superhero AS T1 INNER JOIN publisher AS T2 ON T1.publisher_id = T2.id
```
Corrected gold:
```sql
SELECT CASE WHEN marvel_cnt > dc_cnt THEN 'Marvel Comics' ELSE 'DC Comics' END AS publisher_with_more_superheroes,
        dc_cnt - marvel_cnt AS difference
FROM (
    SELECT SUM(CASE WHEN p.`publisher_name`='Marvel Comics' THEN 1 END) AS marvel_cnt,
           SUM(CASE WHEN p.`publisher_name`='DC Comics' THEN 1 END)    AS dc_cnt
    FROM `superhero` s
    JOIN `publisher` p ON s.`publisher_id` = p.`id`
) t;
```
`baseline` (attempts 1):
```sql
SELECT 
    (SUM(CASE WHEN `publisher_name` = 'DC Comics' THEN 1 ELSE 0 END) - 
     SUM(CASE WHEN `publisher_name` = 'Marvel Comics' THEN 1 ELSE 0 END)) AS difference
FROM 
    `superhero`
JOIN 
    `publisher` ON `superhero`.`publisher_id` = `publisher`.`id`;
```
baseline (orig ✓, corr ✗):
```sql
SELECT 
    (SUM(CASE WHEN `publisher_name` = 'DC Comics' THEN 1 ELSE 0 END) - 
     SUM(CASE WHEN `publisher_name` = 'Marvel Comics' THEN 1 ELSE 0 END)) AS difference
FROM 
    `superhero`
JOIN 
    `publisher` ON `superhero`.`publisher_id` = `publisher`.`id`;
```
**Label (fill in):** 

## q671 — codebase_community (simple)
**Question:** What is the display name of the user who acquired the first Autobiographer badge?
**Evidence:** Autobiographer is the name of the badge; acquired the first refers to MIN(Date);

Original gold:
```sql
SELECT T1.DisplayName FROM users AS T1 INNER JOIN badges AS T2 ON T1.Id = T2.UserId WHERE T2."Name" = 'Autobiographer' ORDER BY T2.Date LIMIT 1
```
Corrected gold:
```sql
SELECT DISTINCT u.DisplayName FROM users AS u JOIN badges AS b ON u.Id = b.UserId WHERE b.Name = 'Autobiographer' AND b.Date = ( SELECT MIN(Date) FROM badges WHERE Name = 'Autobiographer')
```
`baseline` (attempts 1):
```sql
SELECT `users`.`DisplayName`
FROM `badges`
JOIN `users` ON `badges`.`UserId` = `users`.`Id`
WHERE `badges`.`Name` = 'Autobiographer'
ORDER BY `badges`.`Date` ASC
LIMIT 1
```
baseline (orig ✓, corr ✗):
```sql
SELECT `users`.`DisplayName`
FROM `badges`
JOIN `users` ON `badges`.`UserId` = `users`.`Id`
WHERE `badges`.`Name` = 'Autobiographer'
ORDER BY `badges`.`Date` ASC
LIMIT 1
```
**Label (fill in):** 

## q349 — card_games (moderate)
**Question:** Name the card with the most ruling information and its artist. Also state if the card is a promotional printing.
**Evidence:** with the most ruling information refers to Max(count(rulings.uuid)); the card is the promotional printing refers to isPromo = 1;

Original gold:
```sql
SELECT T1.name, T1.artist, T1.isPromo FROM cards AS T1 WHERE T1.uuid = (SELECT uuid FROM (SELECT uuid, COUNT(*) count_rulings FROM rulings GROUP BY uuid ORDER BY count_rulings DESC LIMIT 1))
```
Corrected gold:
```sql
SELECT DISTINCT c.name, c.artist, c.isPromo FROM cards c INNER JOIN (SELECT uuid FROM rulings GROUP BY uuid HAVING COUNT(id) = ( SELECT MAX(ruling_count) FROM ( SELECT COUNT(id) as ruling_count FROM rulings GROUP BY uuid ) ) ) AS max_rulings ON c.uuid = max_rulings.uuid;
```
`baseline` (attempts 1):
```sql
SELECT c.name, c.artist, c.isPromo
FROM cards c
JOIN rulings r ON c.uuid = r.uuid
GROUP BY c.uuid
ORDER BY COUNT(r.uuid) DESC
LIMIT 1
```
baseline (orig ✓, corr ✗):
```sql
SELECT c.name, c.artist, c.isPromo
FROM cards c
JOIN rulings r ON c.uuid = r.uuid
GROUP BY c.uuid
ORDER BY COUNT(r.uuid) DESC
LIMIT 1
```
**Label (fill in):** 

## q402 — card_games (moderate)
**Question:** What is the percentage of cards which are Story Spotlight cards and do not have a text box?
**Evidence:** Story Spotlight cards and do not have a text box refers to isStorylight = 1 and isTextless = 0; Percentage = DIVIDE(SUM(count(id) where isStorylight = 1 AND isTextless = 0 ), SUM(count(id))) * 100

Original gold:
```sql
SELECT CAST(SUM(CASE WHEN isTextless = 0 AND  isStorySpotlight = 1 THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(id) FROM cards
```
Corrected gold:
```sql
SELECT CAST(SUM(CASE WHEN isTextless = 1 AND isStorySpotlight = 1 THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(id) FROM cards
```
`baseline` (attempts 1):
```sql
SELECT (CAST(SUM(CASE WHEN `isStorySpotlight` = 1 AND `isTextless` = 0 THEN 1 ELSE 0 END) AS REAL) / COUNT(*)) * 100 AS percentage
FROM `cards`;
```
baseline (orig ✓, corr ✗):
```sql
SELECT (CAST(SUM(CASE WHEN `isStorySpotlight` = 1 AND `isTextless` = 0 THEN 1 ELSE 0 END) AS REAL) / COUNT(*)) * 100 AS percentage
FROM `cards`;
```
**Label (fill in):** 

## q212 — toxicology (challenging)
**Question:** Which element is the least numerous in non-carcinogenic molecules?
**Evidence:** label = '-' means molecules are non-carcinogenic; least numerous refers to MIN(COUNT(element));

Original gold:
```sql
SELECT T.element FROM (SELECT T1.element, COUNT(DISTINCT T1.molecule_id) FROM atom AS T1 INNER JOIN molecule AS T2 ON T1.molecule_id = T2.molecule_id WHERE T2.label = '-' GROUP BY T1.element ORDER BY COUNT(DISTINCT T1.molecule_id) ASC LIMIT 1) t
```
Corrected gold:
```sql
SELECT `a`.`element`
FROM `atom` AS `a`
JOIN `molecule` AS `m`  ON `a`.`molecule_id` = `m`.`molecule_id`
WHERE `m`.`label` = '-'
GROUP BY `a`.`element`
HAVING COUNT(*) = (
    SELECT MIN(cnt)
    FROM (
        SELECT COUNT(*) AS cnt
        FROM `atom` AS `a2`
        JOIN `molecule` AS `m2` ON `a2`.`molecule_id` = `m2`.`molecule_id`
        WHERE `m2`.`label` = '-'
        GROUP BY `a2`.`element`
    )
);
```
`baseline` (attempts 1):
```sql
SELECT `element`
FROM `atom`
JOIN `molecule` ON `atom`.`molecule_id` = `molecule`.`molecule_id`
WHERE `molecule`.`label` = '-'
GROUP BY `element`
ORDER BY COUNT(`element`) ASC
LIMIT 1
```
baseline (orig ✓, corr ✗):
```sql
SELECT `element`
FROM `atom`
JOIN `molecule` ON `atom`.`molecule_id` = `molecule`.`molecule_id`
WHERE `molecule`.`label` = '-'
GROUP BY `element`
ORDER BY COUNT(`element`) ASC
LIMIT 1
```
**Label (fill in):** 

## q260 — toxicology (moderate)
**Question:** Calculate the total atoms with triple-bond molecules containing the element phosphorus or bromine.
**Evidence:** triple bond refers to bond_type = '#'; phosphorus refers to element = 'p'; bromine refers to element = 'br'

Original gold:
```sql
SELECT COUNT(T1.atom_id) FROM atom AS T1 INNER JOIN molecule AS T2 ON T1.molecule_id = T2.molecule_id INNER JOIN bond AS T3 ON T2.molecule_id = T3.molecule_id WHERE T3.bond_type = '#' AND T1.element IN ('p', 'br')
```
Corrected gold:
```sql
SELECT COUNT(*) FROM atom WHERE molecule_id IN ( SELECT DISTINCT molecule_id FROM bond WHERE bond_type = '#' ) AND molecule_id IN ( SELECT DISTINCT molecule_id FROM atom WHERE element IN ('p', 'br') )
```
`baseline` (attempts 1):
```sql
SELECT COUNT(DISTINCT a.atom_id) 
FROM atom a
JOIN connected c ON a.atom_id = c.atom_id
JOIN bond b ON c.bond_id = b.bond_id
WHERE b.bond_type = '#' AND a.element IN ('p', 'br')
```
baseline (orig ✓, corr ✗):
```sql
SELECT COUNT(DISTINCT a.atom_id) 
FROM atom a
JOIN connected c ON a.atom_id = c.atom_id
JOIN bond b ON c.bond_id = b.bond_id
WHERE b.bond_type = '#' AND a.element IN ('p', 'br')
```
**Label (fill in):** 

## q24 — california_schools (moderate)
**Question:** Give the names of the schools with the percent eligible for free meals in K-12 is more than 0.1 and test takers whose test score is greater than or equal to 1500?
**Evidence:** Percent eligible for free meals = Free Meal Count (K-12) / Total (Enrollment (K-12)

Original gold:
```sql
SELECT T2."School Name" FROM satscores AS T1 INNER JOIN frpm AS T2 ON T1.cds = T2.CDSCode WHERE CAST(T2."Free Meal Count (K-12)" AS REAL) / T2."Enrollment (K-12)" > 0.1 AND T1.NumGE1500 > 0
```
Corrected gold:
```sql
SELECT T2."School Name"
FROM satscores AS T1 INNER JOIN frpm AS T2 ON T1.cds = T2.CDSCode 
WHERE CAST(T2."Free Meal Count (K-12)" AS REAL) / T2."Enrollment (K-12)" > 0.1 AND T1.NumGE1500 > 0 AND rtype = 'S'
```
`baseline` (attempts 1):
```sql
SELECT DISTINCT f.`School Name`
FROM frpm f
JOIN satscores s ON f.CDSCode = s.cds
WHERE f.`Percent (%) Eligible Free (K-12)` > 0.1
AND s.NumGE1500 > 0
```
baseline (orig ✓, corr ✗):
```sql
SELECT DISTINCT f.`School Name`
FROM frpm f
JOIN satscores s ON f.CDSCode = s.cds
WHERE f.`Percent (%) Eligible Free (K-12)` > 0.1
AND s.NumGE1500 > 0
```
**Label (fill in):** 

## q128 — financial (moderate)
**Question:** List the top nine districts by number of female clients, in descending order.
**Evidence:** districts refers to A2; Female refers to gender = 'F'

Original gold:
```sql
SELECT T2.A2, COUNT(T1.client_id) FROM client AS T1 INNER JOIN district AS T2 ON T1.district_id = T2.district_id WHERE T1.gender = 'F' GROUP BY T2.district_id, T2.A2 ORDER BY COUNT(T1.client_id) DESC LIMIT 9
```
Corrected gold:
```sql
SELECT T2.A2 FROM client AS T1 INNER JOIN district AS T2 ON T1.district_id = T2.district_id WHERE T1.gender = 'F' GROUP BY T2.district_id, T2.A2 ORDER BY COUNT(T1.client_id) DESC LIMIT 9
```
`baseline` (attempts 1):
```sql
SELECT d.A2 AS district, COUNT(c.client_id) AS female_clients_count
FROM client c
JOIN district d ON c.district_id = d.district_id
WHERE c.gender = 'F'
GROUP BY d.A2
ORDER BY female_clients_count DESC
LIMIT 9
```
baseline (orig ✓, corr ✗):
```sql
SELECT d.A2 AS district, COUNT(c.client_id) AS female_clients_count
FROM client c
JOIN district d ON c.district_id = d.district_id
WHERE c.gender = 'F'
GROUP BY d.A2
ORDER BY female_clients_count DESC
LIMIT 9
```
**Label (fill in):** 
