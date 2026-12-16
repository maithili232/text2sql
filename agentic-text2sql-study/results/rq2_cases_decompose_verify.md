# RQ2 cases: `decompose_verify` right under ORIGINAL gold, wrong under CORRECTED gold
27 cases (reverse direction: 7). Baseline on the same 27: right under original in 15, under corrected in 4.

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
`decompose_verify` (attempts 1):
```sql
SELECT 
    SUM(t1.`Price`) AS TotalSpent,
    SUM(CASE WHEN t1.`Date` LIKE '2012-08%' THEN t1.`Price` ELSE 0 END) AS August2012Spent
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

## q1531 — debit_card_specializing (moderate)
**Question:** Who is the top spending customer and how much is the average price per single item purchased by this customer? What currency was being used?
**Evidence:** average price per single item = Total(price) / Total(amount)

Original gold:
```sql
SELECT t.CustomerID AS CustomerID, CAST(SUM(t.Price) AS REAL) / SUM(t.Amount) AS AvgPricePerItem, c.Currency AS Currency FROM transactions_1k AS t JOIN customers AS c ON t.CustomerID = c.CustomerID WHERE t.CustomerID = (SELECT CustomerID FROM (SELECT CustomerID, SUM(Price) AS TotalSpending FROM transactions_1k GROUP BY CustomerID ORDER BY TotalSpending DESC LIMIT 1)) GROUP BY t.CustomerID
```
Corrected gold:
```sql
SELECT c.CustomerID, SUM(t.Price * t.Amount) / SUM(t.Amount) AS average_price_per_item, c.Currency FROM transactions_1k AS t JOIN customers AS c ON t.CustomerID = c.CustomerID WHERE t.CustomerID = ( SELECT CustomerID FROM transactions_1k GROUP BY CustomerID ORDER BY SUM(Amount * Price) DESC LIMIT 1 ) GROUP BY c.CustomerID, c.Currency;
```
`decompose_verify` (attempts 1):
```sql
WITH CustomerSpending AS (
    SELECT 
        t.`CustomerID`, 
        SUM(t.`Price`) AS TotalSpending,
        SUM(t.`Amount`) AS TotalAmount,
        c.`Currency`
    FROM 
        `transactions_1k` t
    JOIN 
        `customers` c ON t.`CustomerID` = c.`CustomerID`
    GROUP BY 
        t.`CustomerID`
),
TopCustomer AS (
    SELECT 
        `CustomerID`, 
        TotalSpending, 
        TotalAmount, 
        `Currency`
    FROM 
        CustomerSpending
    ORDER BY 
        TotalSpending DESC
    LIMIT 1
)
SELECT 
    `CustomerID`, 
    TotalSpending / TotalAmount AS AveragePricePerItem, 
    `Currency`
FROM 
    TopCustomer;
```
baseline (orig ✗, corr ✗):
```sql
SELECT c.CustomerID, c.Currency, SUM(t.Price) AS TotalSpent, SUM(t.Price) / SUM(t.Amount) AS AvgPricePerItem
FROM transactions_1k t
JOIN customers c ON t.CustomerID = c.CustomerID
GROUP BY c.CustomerID, c.Currency
ORDER BY TotalSpent DESC
LIMIT 1;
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
`decompose_verify` (attempts 1):
```sql
SELECT `event`.`event_name`
FROM `budget`
JOIN `event` ON `budget`.`link_to_event` = `event`.`event_id`
WHERE `budget`.`event_status` = 'Closed'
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

## q1028 — european_football_2 (challenging)
**Question:** In Scotland Premier League, which away team won the most during the 2010 season?
**Evidence:** Final result should return the Team.team_long_name; Scotland Premier League refers to League.name = 'Scotland Premier League'; away team refers to away_team_api_id; away team that won the most refers to MAX(SUBTRACT(away_team_goal, home_team_goal) > 0); 2010 season refers to season = '2009/2010'; won the most refers to MAX(COUNT(*));

Original gold:
```sql
SELECT teamInfo.team_long_name FROM League AS leagueData INNER JOIN Match AS matchData ON leagueData.id = matchData.league_id INNER JOIN Team AS teamInfo ON matchData.away_team_api_id = teamInfo.team_api_id WHERE leagueData.name = 'Scotland Premier League' AND matchData.season = '2009/2010' AND matchData.away_team_goal - matchData.home_team_goal > 0 GROUP BY matchData.away_team_api_id ORDER BY COUNT(*) DESC LIMIT 1
```
Corrected gold:
```sql
SELECT DISTINCT t.team_long_name FROM Team t JOIN Match m ON t.team_api_id = m.away_team_api_id JOIN League l ON m.league_id = l.id WHERE l.name = 'Scotland Premier League' AND m.season = '2009/2010' AND m.away_team_goal > m.home_team_goal GROUP BY t.team_api_id, t.team_long_name HAVING COUNT(*) = ( SELECT MAX(win_count) FROM ( SELECT COUNT(*) AS win_count FROM Match m2 JOIN League l2 ON m2.league_id = l2.id WHERE l2.name = 'Scotland Premier League' AND m2.season = '2009/2010' AND m2.away_team_goal > m2.home_team_goal GROUP BY m2.away_team_api_id ) );
```
`decompose_verify` (attempts 3):
```sql
SELECT `Team`.`team_long_name`
FROM `Match`
JOIN `League` ON `Match`.`league_id` = `League`.`id`
JOIN `Team` ON `Match`.`away_team_api_id` = `Team`.`team_api_id`
WHERE `League`.`name` = 'Scotland Premier League' AND `Match`.`season` = '2009/2010' AND `Match`.`away_team_goal` > `Match`.`home_team_goal`
GROUP BY `Match`.`away_team_api_id`
ORDER BY COUNT(*) DESC
LIMIT 1
```
baseline (orig ✗, corr ✗):
```sql
SELECT `Team`.`team_long_name`
FROM `Match`
JOIN `League` ON `Match`.`league_id` = `League`.`id`
JOIN `Team` ON `Match`.`away_team_api_id` = `Team`.`team_api_id`
WHERE `League`.`name` = 'Scotland Premier League' AND `Match`.`season` = '2009/2010' AND `Match`.`away_team_goal` > `Match`.`home_team_goal`
GROUP BY `Team`.`team_long_name`
ORDER BY COUNT(*) DESC
LIMIT 1
```
**Label (fill in):** 

## q880 — formula_1 (challenging)
**Question:** Paul di Resta was in the No. 853 race, what percent faster did he finish in the 853rd race than the next race for the fastest lap speed?
**Evidence:** Paul di Resta refers to the full name of the driver; Full name of the driver refers to drivers.forename ='Paul' and drivers.surname = 'di Resta'; race number refers to raceId; percentage = DIVIDE(SUBTRACT(fastestLapSpeed(raceId = 853), (fastestLapSpeed (raceId = 854)) * 100 , (fastestLapSpeed(raceId = 853))

Original gold:
```sql
SELECT (SUM(IIF(T2.raceId = 853, T2.fastestLapSpeed, 0)) - SUM(IIF(T2.raceId = 854, T2.fastestLapSpeed, 0))) * 100 / SUM(IIF(T2.raceId = 853, T2.fastestLapSpeed, 0)) FROM drivers AS T1 INNER JOIN results AS T2 ON T2.driverId = T1.driverId WHERE T1.forename = 'Paul' AND T1.surname = 'di Resta'
```
Corrected gold:
```sql
SELECT ((MAX(CASE WHEN r.`raceId` = 853 THEN CAST(r.`fastestLapSpeed` AS REAL) END) -
         MAX(CASE WHEN r.`raceId` = 854 THEN CAST(r.`fastestLapSpeed` AS REAL) END)) * 100.0) /
       MAX(CASE WHEN r.`raceId` = 854 THEN CAST(r.`fastestLapSpeed` AS REAL) END) AS percent_faster
FROM `drivers` d
JOIN `results`  r ON d.`driverId` = r.`driverId`
WHERE d.`forename` = 'Paul'
  AND d.`surname`  = 'di Resta';
```
`decompose_verify` (attempts 1):
```sql
SELECT 
    ((r1.fastestLapSpeed - r2.fastestLapSpeed) / r1.fastestLapSpeed) * 100 AS percentage_difference
FROM 
    (SELECT `fastestLapSpeed` 
     FROM results 
     JOIN drivers ON results.driverId = drivers.driverId 
     WHERE drivers.forename = 'Paul' AND drivers.surname = 'di Resta' AND results.raceId = 853) AS r1,
    (SELECT `fastestLapSpeed` 
     FROM results 
     JOIN drivers ON results.driverId = drivers.driverId 
     WHERE drivers.forename = 'Paul' AND drivers.surname = 'di Resta' AND results.raceId = 854) AS r2;
```
baseline (orig ✗, corr ✓):
```sql
SELECT 
    ((r1."fastestLapSpeed" - r2."fastestLapSpeed") / r2."fastestLapSpeed") * 100 AS percent_faster
FROM 
    (SELECT "fastestLapSpeed"
     FROM results
     JOIN drivers ON results."driverId" = drivers."driverId"
     WHERE drivers."forename" = 'Paul' AND drivers."surname" = 'di Resta' AND results."raceId" = 853) r1,
    (SELECT "fastestLapSpeed"
     FROM results
     JOIN drivers ON results."driverId" = drivers."driverId"
     WHERE drivers."forename" = 'Paul' AND drivers."surname" = 'di Resta' AND results."raceId" = 854) r2;
```
**Label (fill in):** 

## q892 — formula_1 (moderate)
**Question:** State the driver with the most points scored. Find his full name and the number of points.
**Evidence:** the most points scored refers to max(points); Full name of the driver refers to drivers.forename and drivers.surname;

Original gold:
```sql
SELECT T3.forename, T3.surname, T2.points FROM races AS T1 INNER JOIN driverStandings AS T2 ON T2.raceId = T1.raceId INNER JOIN drivers AS T3 ON T3.driverId = T2.driverId ORDER BY T2.points DESC LIMIT 1
```
Corrected gold:
```sql
SELECT d.`forename`, d.`surname`, SUM(r.`points`) AS total_points
FROM `results` r
JOIN `drivers` d ON d.`driverId` = r.`driverId`
GROUP BY r.`driverId`
ORDER BY total_points DESC
LIMIT 1;
```
`decompose_verify` (attempts 1):
```sql
SELECT `drivers`.`forename`, `drivers`.`surname`, `driverStandings`.`points`
FROM `driverStandings`
JOIN `drivers` ON `driverStandings`.`driverId` = `drivers`.`driverId`
WHERE `driverStandings`.`points` = (SELECT MAX(`points`) FROM `driverStandings`)
```
baseline (orig ✗, corr ✗):
```sql
SELECT d.forename || ' ' || d.surname AS full_name, ds.points
FROM driverStandings ds
JOIN drivers d ON ds.driverId = d.driverId
ORDER BY ds.points DESC
LIMIT 1;
```
**Label (fill in):** 

## q930 — formula_1 (simple)
**Question:** In which Formula_1 races did Lewis Hamilton rank the highest?
**Evidence:** rank the highest refers to min(rank); Lewis Hamilton refers to the full name of the driver; Full name of the driver refers to drivers.forename and drivers.surname;

Original gold:
```sql
SELECT name FROM races WHERE raceId IN ( SELECT raceId FROM results WHERE rank = 0 AND driverId = ( SELECT driverId FROM drivers WHERE forename = 'Lewis' AND surname = 'Hamilton' ) )
```
Corrected gold:
```sql
SELECT name FROM races WHERE raceId IN ( SELECT raceId FROM results WHERE rank = 1 AND driverId = ( SELECT driverId FROM drivers WHERE forename = 'Lewis' AND surname = 'Hamilton' ) )
```
`decompose_verify` (attempts 1):
```sql
SELECT r.`name`
FROM `results` res
JOIN `drivers` d ON res.driverId = d.driverId
JOIN `races` r ON res.raceId = r.raceId
WHERE d.forename = 'Lewis' AND d.surname = 'Hamilton'
AND res.rank = (
    SELECT MIN(rank)
    FROM `results` res2
    WHERE res2.driverId = d.driverId
)
```
baseline (orig ✗, corr ✗):
```sql
SELECT DISTINCT `races`.`name`
FROM `results`
JOIN `drivers` ON `results`.`driverId` = `drivers`.`driverId`
JOIN `races` ON `results`.`raceId` = `races`.`raceId`
WHERE `drivers`.`forename` = 'Lewis' AND `drivers`.`surname` = 'Hamilton'
ORDER BY `results`.`rank` ASC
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
`decompose_verify` (attempts 1):
```sql
SELECT `superhero`.`superhero_name`
FROM `hero_attribute`
JOIN `attribute` ON `hero_attribute`.`attribute_id` = `attribute`.`id`
JOIN `superhero` ON `hero_attribute`.`hero_id` = `superhero`.`id`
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
`decompose_verify` (attempts 1):
```sql
SELECT 
    (SUM(CASE WHEN `publisher`.`publisher_name` = 'Marvel Comics' THEN 1 ELSE 0 END) - 
     SUM(CASE WHEN `publisher`.`publisher_name` = 'DC Comics' THEN 1 ELSE 0 END)) AS difference
FROM 
    `superhero`
JOIN 
    `publisher` ON `superhero`.`publisher_id` = `publisher`.`id`
WHERE 
    `publisher`.`publisher_name` IN ('Marvel Comics', 'DC Comics');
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
`decompose_verify` (attempts 1):
```sql
SELECT AVG(`weight_kg`) 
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
`decompose_verify` (attempts 1):
```sql
SELECT `superhero`.`superhero_name`, `publisher`.`publisher_name`
FROM `superhero`
JOIN `publisher` ON `superhero`.`publisher_id` = `publisher`.`id`
WHERE `superhero`.`hair_colour_id` = `superhero`.`skin_colour_id`
  AND `superhero`.`hair_colour_id` = `superhero`.`eye_colour_id`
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

## q791 — superhero (simple)
**Question:** Calculate the average height for all superhero.
**Evidence:** average = DIVIDE(SUM(height_cm), COUNT(all heros));

Original gold:
```sql
SELECT CAST(SUM(height_cm) AS REAL) / COUNT(id) FROM superhero
```
Corrected gold:
```sql
SELECT AVG(height_cm) FROM superhero WHERE height_cm > 0;
```
`decompose_verify` (attempts 2):
```sql
SELECT SUM(`height_cm`) * 1.0 / COUNT(*) FROM `superhero`;
```
baseline (orig ✗, corr ✗):
```sql
SELECT AVG(`height_cm`) AS average_height FROM `superhero`;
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
`decompose_verify` (attempts 1):
```sql
SELECT `superhero`.`superhero_name`
FROM `superhero`
JOIN `hero_attribute` ON `superhero`.`id` = `hero_attribute`.`hero_id`
JOIN `attribute` ON `hero_attribute`.`attribute_id` = `attribute`.`id`
WHERE `attribute`.`attribute_name` = 'Speed'
ORDER BY `hero_attribute`.`attribute_value` DESC
LIMIT 1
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
`decompose_verify` (attempts 1):
```sql
SELECT 
    (SUM(CASE WHEN `publisher`.`publisher_name` = 'DC Comics' THEN 1 ELSE 0 END) - 
     SUM(CASE WHEN `publisher`.`publisher_name` = 'Marvel Comics' THEN 1 ELSE 0 END)) AS difference
FROM 
    `superhero`
JOIN 
    `publisher` ON `superhero`.`publisher_id` = `publisher`.`id`
WHERE 
    `publisher`.`publisher_name` IN ('DC Comics', 'Marvel Comics');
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

## q557 — codebase_community (moderate)
**Question:** Among the posts with a score of over 5, what is the percentage of them being owned by an elder user?
**Evidence:** score of over 5 refers to Score > 5; elder user refers to Age > 65; percentage = Divide (Count(Id where Age>65), Count(Id)) * 100

Original gold:
```sql
SELECT CAST(SUM(IIF(T2.Age > 65, 1, 0)) AS REAL) * 100 / COUNT(T1.Id) FROM posts AS T1 INNER JOIN users AS T2 ON T1.OwnerUserId = T2.Id WHERE T1.Score > 5
```
Corrected gold:
```sql
SELECT CAST(SUM(IIF(T2.Age > 65, 1, 0)) AS REAL) * 100 / COUNT(T1.Id) FROM posts AS T1 LEFT JOIN users AS T2 ON T1.OwnerUserId = T2.Id WHERE T1.Score > 5
```
`decompose_verify` (attempts 1):
```sql
SELECT 
    (CAST(COUNT(DISTINCT p.Id) FILTER (WHERE u.Age > 65) AS FLOAT) / COUNT(DISTINCT p.Id)) * 100 AS percentage
FROM 
    posts p
JOIN 
    users u ON p.OwnerUserId = u.Id
WHERE 
    p.Score > 5;
```
baseline (orig ✗, corr ✓):
```sql
SELECT 
    (CAST(COUNT(DISTINCT p.Id) AS FLOAT) / (SELECT COUNT(DISTINCT p1.Id) FROM posts p1 WHERE p1.Score > 5) * 100) AS percentage
FROM 
    posts p
JOIN 
    users u ON p.OwnerUserId = u.Id
WHERE 
    p.Score > 5 AND u.Age > 65;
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
`decompose_verify` (attempts 3):
```sql
SELECT `users`.`DisplayName`
FROM `badges`
JOIN `users` ON `badges`.`UserId` = `users`.`Id`
WHERE `badges`.`Name` = 'Autobiographer'
AND `badges`.`Id` = (
    SELECT `Id`
    FROM `badges`
    WHERE `Name` = 'Autobiographer'
    ORDER BY `Date` ASC, `Id` ASC
    LIMIT 1
)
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

## q347 — card_games (moderate)
**Question:** Find all cards illustrated by Stephen Daniel and describe the text of the ruling of these cards. State if these cards have missing or degraded properties and values.
**Evidence:** cards have missing or degraded properties and value refers to hasContentWarning = 1; 'Stephen Daniele' is artist; Find all cards refers to return card id

Original gold:
```sql
SELECT T1.id, T2.text, T1.hasContentWarning FROM cards AS T1 INNER JOIN rulings AS T2 ON T1.uuid = T2.uuid WHERE T1.artist = 'Stephen Daniele'
```
Corrected gold:
```sql
SELECT T1.id, T2.text, T1.hasContentWarning FROM cards AS T1 LEFT JOIN rulings AS T2 ON T1.uuid = T2.uuid WHERE T1.artist = 'Stephen Daniele'
```
`decompose_verify` (attempts 3):
```sql
SELECT c.id, r.text, c.hasContentWarning
FROM cards c
JOIN rulings r ON c.uuid = r.uuid
WHERE c.artist = 'Stephen Daniele';
```
baseline (orig ✗, corr ✗):
```sql
SELECT c.id, r.text, 
       CASE WHEN c.hasContentWarning = 1 THEN 'Yes' ELSE 'No' END AS has_missing_or_degraded_properties
FROM cards c
JOIN rulings r ON c.uuid = r.uuid
WHERE c.artist = 'Stephen Daniele';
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
`decompose_verify` (attempts 3):
```sql
SELECT c.name, c.artist, c.isPromo
FROM cards c
JOIN (
    SELECT uuid, COUNT(*) as ruling_count
    FROM rulings
    GROUP BY uuid
    ORDER BY ruling_count DESC
    LIMIT 1
) r ON c.uuid = r.uuid
WHERE c.isPromo = 1 OR NOT EXISTS (
    SELECT 1
    FROM cards c2
    JOIN (
        SELECT uuid, COUNT(*) as ruling_count
        FROM rulings
        GROUP BY uuid
        ORDER BY ruling_count DESC
        LIMIT 1
    ) r2 ON c2.uuid = r2.uuid
    WHERE c2.isPromo = 1
)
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
`decompose_verify` (attempts 1):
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
`decompose_verify` (attempts 1):
```sql
SELECT `element`
FROM `atom`
WHERE `molecule_id` IN (
    SELECT `molecule_id`
    FROM `molecule`
    WHERE `label` = '-'
)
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
`decompose_verify` (attempts 2):
```sql
SELECT COUNT(DISTINCT `atom`.`atom_id`) 
FROM `atom`
JOIN (
    SELECT DISTINCT `molecule_id`
    FROM `bond`
    WHERE `bond_type` = '#'
) AS `triple_bond_molecules` ON `atom`.`molecule_id` = `triple_bond_molecules`.`molecule_id`
WHERE `atom`.`element` = 'p' OR `atom`.`element` = 'br'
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

## q11 — california_schools (simple)
**Question:** Please list the codes of the schools with a total enrollment of over 500.
**Evidence:** Total enrollment can be represented by "Enrollment (K-12)" + "Enrollment (Ages 5-17)"

Original gold:
```sql
SELECT T2.CDSCode FROM schools AS T1 INNER JOIN frpm AS T2 ON T1.CDSCode = T2.CDSCode WHERE T2."Enrollment (K-12)" + T2."Enrollment (Ages 5-17)" > 500
```
Corrected gold:
```sql
SELECT T2.CDSCode
FROM schools AS T1 INNER JOIN frpm AS T2 ON T1.CDSCode = T2.CDSCode 
WHERE T2."Enrollment (K-12)" + T2."Enrollment (Ages 5-17)" > 500
AND School is  not NULL
```
`decompose_verify` (attempts 1):
```sql
SELECT `CDSCode`
FROM frpm
WHERE `Enrollment (K-12)` + `Enrollment (Ages 5-17)` > 500
```
baseline (orig ✗, corr ✗):
```sql
SELECT `School Code`
FROM frpm
WHERE `Enrollment (K-12)` + `Enrollment (Ages 5-17)` > 500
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
`decompose_verify` (attempts 1):
```sql
SELECT `frpm`.`School Name`
FROM `frpm`
JOIN `satscores` ON `frpm`.`CDSCode` = `satscores`.`cds`
WHERE `frpm`.`Percent (%) Eligible Free (K-12)` > 0.1
AND `satscores`.`NumGE1500` > 0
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

## q48 — california_schools (moderate)
**Question:** What is the ratio of merged Unified School District schools in Orange County to merged Elementary School District schools?
**Evidence:** Elementary School District refers to DOC = 52; Unified School District refers to DOC = 54.

Original gold:
```sql
SELECT CAST(SUM(CASE WHEN DOC = 54 THEN 1 ELSE 0 END) AS REAL) / SUM(CASE WHEN DOC = 52 THEN 1 ELSE 0 END) FROM schools WHERE StatusType = 'Merged' AND County = 'Orange'
```
Corrected gold:
```sql
SELECT CAST((
SELECT COUNT(*) FROM schools 
WHERE County = 'Orange' AND DOC = '54' AND StatusType = 'Merged' AND school is not null) AS REAL) 
/ (SELECT COUNT(*) FROM schools WHERE DOC = '52' AND StatusType = 'Merged' AND school is not null) AS ratio;
```
`decompose_verify` (attempts 1):
```sql
SELECT 
    (SELECT COUNT(*) FROM `schools` WHERE `County` = 'Orange' AND `StatusType` = 'Merged' AND `DOC` = '54') * 1.0 /
    (SELECT COUNT(*) FROM `schools` WHERE `County` = 'Orange' AND `StatusType` = 'Merged' AND `DOC` = '52') AS ratio
```
baseline (orig ✗, corr ✗):
```sql
SELECT 
    (SELECT COUNT(*) 
     FROM `schools` 
     WHERE `County` = 'Orange' AND `DOC` = '54')::FLOAT / 
    (SELECT COUNT(*) 
     FROM `schools` 
     WHERE `County` = 'Orange' AND `DOC` = '52') AS ratio
```
**Label (fill in):** 

## q83 — california_schools (challenging)
**Question:** List the cities with schools offering a Kindergarten to 8th grade span with Multiple Provision Types, and indicate how many schools are there for each city.
**Evidence:** Kindergarten to 8th grade refers to K-8; 'Offers a magnet program' means Magnet = 1; Multiple Provision Types refers to "NSLP Provision Status" = 'Multiple Provision Types'

Original gold:
```sql
SELECT T2.City, COUNT(T2.CDSCode) FROM frpm AS T1 INNER JOIN schools AS T2 ON T1.CDSCode = T2.CDSCode WHERE T2.Magnet = 1 AND T2.GSoffered = 'K-8' AND T1."NSLP Provision Status" = 'Multiple Provision Types' GROUP BY T2.City
```
Corrected gold:
```sql
SELECT s.City, COUNT(*) AS school_count FROM schools s JOIN frpm f ON s.CDSCode = f.CDSCode WHERE s.GSoffered = 'K-8' AND f."NSLP Provision Status" = 'Multiple Provision Types' GROUP BY s.City
```
`decompose_verify` (attempts 1):
```sql
SELECT `schools`.`City`, COUNT(`frpm`.`CDSCode`) AS SchoolCount
FROM `frpm`
JOIN `schools` ON `frpm`.`CDSCode` = `schools`.`CDSCode`
WHERE `frpm`.`Low Grade` = 'K'
  AND `frpm`.`High Grade` = '8'
  AND `frpm`.`NSLP Provision Status` = 'Multiple Provision Types'
  AND `schools`.`Magnet` = 1
GROUP BY `schools`.`City`
```
baseline (orig ✗, corr ✓):
```sql
SELECT `City`, COUNT(*) AS `Number of Schools`
FROM `schools`
JOIN `frpm` ON `schools`.`CDSCode` = `frpm`.`CDSCode`
WHERE `frpm`.`Low Grade` = 'K' AND `frpm`.`High Grade` = '8' AND `frpm`.`NSLP Provision Status` = 'Multiple Provision Types'
GROUP BY `City`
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
`decompose_verify` (attempts 2):
```sql
SELECT d.A2 AS district_name, COUNT(c.client_id) AS female_count
FROM client c
JOIN district d ON c.district_id = d.district_id
WHERE c.gender = 'F'
GROUP BY d.A2
ORDER BY female_count DESC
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

## q194 — financial (moderate)
**Question:** Provide the IDs and age of the client with high level credit card, which is eligible for loans.
**Evidence:** the credit card is high-level refers to card.type = 'gold'; eligible for loans refers to disp.type = 'OWNER'

Original gold:
```sql
SELECT T1.client_id, STRFTIME('%Y', CURRENT_TIMESTAMP) - STRFTIME('%Y', T3.birth_date) FROM disp AS T1 INNER JOIN card AS T2 ON T2.disp_id = T1.disp_id INNER JOIN client AS T3 ON T1.client_id = T3.client_id WHERE T2.type = 'gold' AND T1.type = 'OWNER'
```
Corrected gold:
```sql
SELECT T1.client_id, (CAST(STRFTIME('%Y', CURRENT_TIMESTAMP) AS INTEGER) - CAST(STRFTIME('%Y', T3.birth_date) AS INTEGER)) - CASE WHEN STRFTIME('%m-%d', CURRENT_TIMESTAMP) < STRFTIME('%m-%d', T3.birth_date) THEN 1 ELSE 0 END AS age FROM disp AS T1 JOIN card AS T2 ON T2.disp_id = T1.disp_id JOIN client AS T3 ON T3.client_id = T1.client_id WHERE T2.type = 'gold' AND T1.type = 'OWNER';
```
`decompose_verify` (attempts 1):
```sql
SELECT `client`.`client_id`, 
       (strftime('%Y', 'now') - strftime('%Y', `client`.`birth_date`)) AS age
FROM `client`
JOIN `disp` ON `client`.`client_id` = `disp`.`client_id`
JOIN `card` ON `disp`.`disp_id` = `card`.`disp_id`
WHERE `card`.`type` = 'gold' AND `disp`.`type` = 'OWNER'
```
baseline (orig ✗, corr ✓):
```sql
SELECT `client`.`client_id`, 
       (strftime('%Y', 'now') - strftime('%Y', `client`.`birth_date`)) - 
       (strftime('%m-%d', 'now') < strftime('%m-%d', `client`.`birth_date`)) AS age
FROM `client`
JOIN `disp` ON `client`.`client_id` = `disp`.`client_id`
JOIN `card` ON `disp`.`disp_id` = `card`.`disp_id`
WHERE `card`.`type` = 'gold' AND `disp`.`type` = 'OWNER';
```
**Label (fill in):** 
