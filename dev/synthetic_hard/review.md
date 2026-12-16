# Synthetic-hard question review

For each question check: (1) the question is unambiguous, (2) the evidence is correct and sufficient, (3) the gold SQL answers the question as asked, (4) the gold answer looks plausible. Mark OK or write what is wrong.

## q1 · water_utility · simple
**Q:** How many accounts are currently active?
**Evidence:** active account refers to STAT = 'A'
```sql
SELECT COUNT(*) FROM ACCT_MSTR WHERE STAT = 'A'
```
**Gold answer:** `[(1032,)]`

**Review:** 

## q2 · water_utility · simple
**Q:** How many commercial accounts are there in the Old Town zone?
**Evidence:** commercial refers to RS_TYP = 'COM'; Old Town refers to ZN_NM = 'Old Town'
```sql
SELECT COUNT(*) FROM ACCT_MSTR AS a JOIN DIST_ZONE AS z ON a.ZN_CD = z.ZN_CD WHERE a.RS_TYP = 'COM' AND z.ZN_NM = 'Old Town'
```
**Gold answer:** `[(22,)]`

**Review:** 

## q3 · water_utility · simple
**Q:** List the names of all distribution zones with water pressure above 500 kPa.
**Evidence:** water pressure refers to PRS_KPA; zone name refers to ZN_NM
```sql
SELECT ZN_NM FROM DIST_ZONE WHERE PRS_KPA > 500
```
**Gold answer:** `[('Harbor Hill',), ('Market Flats',), ('Westfold',)]`

**Review:** 

## q4 · water_utility · simple
**Q:** How many residential accounts receive the senior discount?
**Evidence:** residential refers to RS_TYP = 'RES'; receive the senior discount refers to "Senior Disc (Y/N)" = 'Y'
```sql
SELECT COUNT(*) FROM ACCT_MSTR WHERE RS_TYP = 'RES' AND "Senior Disc (Y/N)" = 'Y'
```
**Gold answer:** `[(226,)]`

**Review:** 

## q5 · water_utility · simple
**Q:** What is the 2025 rate per kilolitre for the top tier of industrial customers?
**Evidence:** industrial refers to RS_TYP = 'IND'; top tier refers to MAX_KL IS NULL; 2025 refers to EFF_YR = 2025
```sql
SELECT RATE_PER_KL FROM RATE_SCHED WHERE RS_TYP = 'IND' AND MAX_KL IS NULL AND EFF_YR = 2025
```
**Gold answer:** `[(1.113,)]`

**Review:** 

## q6 · water_utility · simple
**Q:** How many leak tickets of severity 3 were reported in 2025?
**Evidence:** reported in 2025 refers to RPT_DT LIKE '2025%'
```sql
SELECT COUNT(*) FROM LEAK_TKT WHERE SEV = 3 AND RPT_DT LIKE '2025%'
```
**Gold answer:** `[(29,)]`

**Review:** 

## q7 · water_utility · simple
**Q:** How many leak tickets are still unresolved?
**Evidence:** unresolved refers to RSLV_DT IS NULL
```sql
SELECT COUNT(*) FROM LEAK_TKT WHERE RSLV_DT IS NULL
```
**Gold answer:** `[(40,)]`

**Review:** 

## q8 · water_utility · simple
**Q:** How many meter readings were estimated rather than actually read?
**Evidence:** estimated refers to EST_FLG = 1
```sql
SELECT COUNT(*) FROM MTR_RD WHERE EST_FLG = 1
```
**Gold answer:** `[(899,)]`

**Review:** 

## q9 · water_utility · simple
**Q:** How many meters made by Meterix have a size of 50 mm?
**Evidence:** made by refers to MFR; size refers to SZ_MM
```sql
SELECT COUNT(*) FROM MTR WHERE MFR = 'Meterix' AND SZ_MM = 50
```
**Gold answer:** `[(89,)]`

**Review:** 

## q10 · water_utility · simple
**Q:** What was the total amount billed for the March 2025 billing period?
**Evidence:** March 2025 billing period refers to PRD = '202503'; amount billed refers to AMT_DUE
```sql
SELECT SUM(AMT_DUE) FROM BILL_HDR WHERE PRD = '202503'
```
**Gold answer:** `[(70090.53,)]`

**Review:** 

## q11 · water_utility · simple
**Q:** How many payments were made by direct debit?
**Evidence:** direct debit refers to CHNL = 'DD'
```sql
SELECT COUNT(*) FROM PYMT WHERE CHNL = 'DD'
```
**Gold answer:** `[(4121,)]`

**Review:** 

## q12 · water_utility · simple
**Q:** How many accounts opened in 2019 have since been closed?
**Evidence:** opened in 2019 refers to OPEN_DT LIKE '2019%'; closed refers to STAT = 'C'
```sql
SELECT COUNT(*) FROM ACCT_MSTR WHERE OPEN_DT LIKE '2019%' AND STAT = 'C'
```
**Gold answer:** `[(10,)]`

**Review:** 

## q13 · water_utility · simple
**Q:** What is the average elevation of the zones whose code starts with S?
**Evidence:** elevation refers to ELEV_M; zone code refers to ZN_CD
```sql
SELECT AVG(ELEV_M) FROM DIST_ZONE WHERE ZN_CD LIKE 'S%'
```
**Gold answer:** `[(49.0,)]`

**Review:** 

## q14 · water_utility · simple
**Q:** How many meter readings are missing a value?
**Evidence:** a missing reading is recorded as RD_VAL = 0
```sql
SELECT COUNT(*) FROM MTR_RD WHERE RD_VAL = 0
```
**Gold answer:** `[(349,)]`

**Review:** 

## q15 · water_utility · simple
**Q:** What is the highest amount due on a single bill?
**Evidence:** amount due refers to AMT_DUE
```sql
SELECT MAX(AMT_DUE) FROM BILL_HDR
```
**Gold answer:** `[(1121.26,)]`

**Review:** 

## q16 · water_utility · simple
**Q:** How many accounts are suspended?
**Evidence:** suspended refers to STAT = 'S'
```sql
SELECT COUNT(*) FROM ACCT_MSTR WHERE STAT = 'S'
```
**Gold answer:** `[(50,)]`

**Review:** 

## q17 · water_utility · simple
**Q:** List the account numbers of industrial customers in zone W1.
**Evidence:** industrial refers to RS_TYP = 'IND'; zone W1 refers to ZN_CD = 'W1'
```sql
SELECT ACCT_NO FROM ACCT_MSTR WHERE RS_TYP = 'IND' AND ZN_CD = 'W1'
```
**Gold answer:** `[('W00013',), ('W00258',)]`

**Review:** 

## q18 · water_utility · simple
**Q:** What was the total estimated water loss from all leak tickets in Quarry Rise?
**Evidence:** estimated water loss refers to EST_LOSS_KL; Quarry Rise refers to ZN_NM = 'Quarry Rise'
```sql
SELECT SUM(l.EST_LOSS_KL) FROM LEAK_TKT AS l JOIN DIST_ZONE AS z ON l.ZN_CD = z.ZN_CD WHERE z.ZN_NM = 'Quarry Rise'
```
**Gold answer:** `[(2761.6,)]`

**Review:** 

## q19 · water_utility · moderate
**Q:** Which zone has the most active residential accounts? Give the zone name.
**Evidence:** active refers to STAT = 'A'; residential refers to RS_TYP = 'RES'; zone name refers to ZN_NM
```sql
SELECT z.ZN_NM FROM ACCT_MSTR AS a JOIN DIST_ZONE AS z ON a.ZN_CD = z.ZN_CD WHERE a.STAT = 'A' AND a.RS_TYP = 'RES' GROUP BY z.ZN_CD, z.ZN_NM HAVING COUNT(*) = (SELECT MAX(c) FROM (SELECT COUNT(*) AS c FROM ACCT_MSTR WHERE STAT = 'A' AND RS_TYP = 'RES' GROUP BY ZN_CD))
```
**Gold answer:** `[('Southbank',)]`

**Review:** 

## q20 · water_utility · moderate
**Q:** What is the average monthly water usage of commercial accounts in 2025?
**Evidence:** commercial refers to RS_TYP = 'COM'; monthly water usage refers to USG_KL of a bill; 2025 refers to PRD LIKE '2025%'
```sql
SELECT AVG(b.USG_KL) FROM BILL_HDR AS b JOIN ACCT_MSTR AS a ON b.ACCT_NO = a.ACCT_NO WHERE a.RS_TYP = 'COM' AND b.PRD LIKE '2025%'
```
**Gold answer:** `[(73.6546408045977,)]`

**Review:** 

## q21 · water_utility · moderate
**Q:** How many bills were paid after their due date?
**Evidence:** paid after the due date refers to PAID_DT > DUE_DT
```sql
SELECT COUNT(*) FROM PYMT AS p JOIN BILL_HDR AS b ON p.BILL_ID = b.BILL_ID WHERE p.PAID_DT > b.DUE_DT
```
**Gold answer:** `[(1378,)]`

**Review:** 

## q22 · water_utility · moderate
**Q:** How many bills have no payment recorded?
**Evidence:** a bill has no payment recorded if it has no row in PYMT
```sql
SELECT COUNT(*) FROM BILL_HDR AS b WHERE NOT EXISTS (SELECT 1 FROM PYMT AS p WHERE p.BILL_ID = b.BILL_ID)
```
**Gold answer:** `[(1245,)]`

**Review:** 

## q23 · water_utility · moderate
**Q:** What percentage of payments were made online?
**Evidence:** online refers to CHNL = 'ONL'; percentage = COUNT(CHNL = 'ONL') * 100 / COUNT(*)
```sql
SELECT CAST(SUM(CASE WHEN CHNL = 'ONL' THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(*) FROM PYMT
```
**Gold answer:** `[(45.14013118664281,)]`

**Review:** 

## q24 · water_utility · moderate
**Q:** What is the total amount paid across all bills of account W00042?
**Evidence:** amount paid refers to PAID_AMT
```sql
SELECT SUM(p.PAID_AMT) FROM PYMT AS p JOIN BILL_HDR AS b ON p.BILL_ID = b.BILL_ID WHERE b.ACCT_NO = 'W00042'
```
**Gold answer:** `[(406.79,)]`

**Review:** 

## q25 · water_utility · moderate
**Q:** How many accounts only partially paid at least one bill?
**Evidence:** partially paid refers to PAID_AMT < AMT_DUE
```sql
SELECT COUNT(DISTINCT b.ACCT_NO) FROM BILL_HDR AS b JOIN PYMT AS p ON p.BILL_ID = b.BILL_ID WHERE p.PAID_AMT < b.AMT_DUE
```
**Gold answer:** `[(598,)]`

**Review:** 

## q26 · water_utility · moderate
**Q:** Which meter manufacturer has the most meters installed for industrial accounts?
**Evidence:** manufacturer refers to MFR; industrial refers to RS_TYP = 'IND'
```sql
SELECT m.MFR FROM MTR AS m JOIN ACCT_MSTR AS a ON m.ACCT_NO = a.ACCT_NO WHERE a.RS_TYP = 'IND' GROUP BY m.MFR HAVING COUNT(*) = (SELECT MAX(c) FROM (SELECT COUNT(*) AS c FROM MTR AS m2 JOIN ACCT_MSTR AS a2 ON m2.ACCT_NO = a2.ACCT_NO WHERE a2.RS_TYP = 'IND' GROUP BY m2.MFR))
```
**Gold answer:** `[('Aquanta',)]`

**Review:** 

## q27 · water_utility · moderate
**Q:** How many leak tickets took more than 14 days to resolve?
**Evidence:** days to resolve = julianday(RSLV_DT) - julianday(RPT_DT)
```sql
SELECT COUNT(*) FROM LEAK_TKT WHERE julianday(RSLV_DT) - julianday(RPT_DT) > 14
```
**Gold answer:** `[(155,)]`

**Review:** 

## q28 · water_utility · moderate
**Q:** What is the average resolution time in days for severity 3 leaks?
**Evidence:** resolution time = julianday(RSLV_DT) - julianday(RPT_DT); only resolved tickets have RSLV_DT
```sql
SELECT AVG(julianday(RSLV_DT) - julianday(RPT_DT)) FROM LEAK_TKT WHERE SEV = 3 AND RSLV_DT IS NOT NULL
```
**Gold answer:** `[(11.883720930232558,)]`

**Review:** 

## q29 · water_utility · moderate
**Q:** How many accounts have more than one meter?
**Evidence:** (none)
```sql
SELECT COUNT(*) FROM (SELECT ACCT_NO FROM MTR GROUP BY ACCT_NO HAVING COUNT(*) > 1)
```
**Gold answer:** `[(109,)]`

**Review:** 

## q30 · water_utility · moderate
**Q:** What was the total water usage billed in Harbor Hill in July 2025?
**Evidence:** Harbor Hill refers to ZN_NM = 'Harbor Hill'; July 2025 refers to PRD = '202507'; water usage refers to USG_KL
```sql
SELECT SUM(b.USG_KL) FROM BILL_HDR AS b JOIN ACCT_MSTR AS a ON b.ACCT_NO = a.ACCT_NO JOIN DIST_ZONE AS z ON a.ZN_CD = z.ZN_CD WHERE z.ZN_NM = 'Harbor Hill' AND b.PRD = '202507'
```
**Gold answer:** `[(5099.71,)]`

**Review:** 

## q31 · water_utility · moderate
**Q:** How many residential accounts used more than 25 kilolitres in at least one month?
**Evidence:** residential refers to RS_TYP = 'RES'; used more than 25 kilolitres in a month refers to USG_KL > 25 on a bill
```sql
SELECT COUNT(DISTINCT b.ACCT_NO) FROM BILL_HDR AS b JOIN ACCT_MSTR AS a ON b.ACCT_NO = a.ACCT_NO WHERE a.RS_TYP = 'RES' AND b.USG_KL > 25
```
**Gold answer:** `[(86,)]`

**Review:** 

## q32 · water_utility · moderate
**Q:** What is the customer name of account W00315 and which zone is it in?
**Evidence:** customer name refers to CUST_NM; zone refers to ZN_NM
```sql
SELECT a.CUST_NM, z.ZN_NM FROM ACCT_MSTR AS a JOIN DIST_ZONE AS z ON a.ZN_CD = z.ZN_CD WHERE a.ACCT_NO = 'W00315'
```
**Gold answer:** `[('Dara Eklund', 'Southbank')]`

**Review:** 

## q33 · water_utility · moderate
**Q:** For each payment channel, how many payments were made late?
**Evidence:** late refers to PAID_DT > DUE_DT; payment channel refers to CHNL
```sql
SELECT p.CHNL, COUNT(*) FROM PYMT AS p JOIN BILL_HDR AS b ON p.BILL_ID = b.BILL_ID WHERE p.PAID_DT > b.DUE_DT GROUP BY p.CHNL
```
**Gold answer:** `[('CHQ', 107), ('CSH', 158), ('DD', 493), ('ONL', 620)]`

**Review:** 

## q34 · water_utility · moderate
**Q:** How many leak tickets linked to a customer account were reported in zones with an elevation above 100 metres?
**Evidence:** linked to a customer account refers to ACCT_NO IS NOT NULL; elevation refers to ELEV_M
```sql
SELECT COUNT(*) FROM LEAK_TKT AS l JOIN DIST_ZONE AS z ON l.ZN_CD = z.ZN_CD WHERE l.ACCT_NO IS NOT NULL AND z.ELEV_M > 100
```
**Gold answer:** `[(52,)]`

**Review:** 

## q35 · water_utility · moderate
**Q:** Among residential accounts, what is the average bill amount for accounts with the senior discount and for accounts without it?
**Evidence:** residential refers to RS_TYP = 'RES'; senior discount refers to "Senior Disc (Y/N)" = 'Y'; bill amount refers to AMT_DUE
```sql
SELECT AVG(CASE WHEN a."Senior Disc (Y/N)" = 'Y' THEN b.AMT_DUE END), AVG(CASE WHEN a."Senior Disc (Y/N)" = 'N' THEN b.AMT_DUE END) FROM BILL_HDR AS b JOIN ACCT_MSTR AS a ON b.ACCT_NO = a.ACCT_NO WHERE a.RS_TYP = 'RES'
```
**Gold answer:** `[(28.86158905228758, 28.65249874308698)]`

**Review:** 

## q36 · water_utility · moderate
**Q:** How many meters were installed before the account they belong to was opened?
**Evidence:** installed refers to INST_DT; opened refers to OPEN_DT
```sql
SELECT COUNT(*) FROM MTR AS m JOIN ACCT_MSTR AS a ON m.ACCT_NO = a.ACCT_NO WHERE m.INST_DT < a.OPEN_DT
```
**Gold answer:** `[(573,)]`

**Review:** 

## q37 · water_utility · moderate
**Q:** List the names of zones that had at least 10 severity 2 leak tickets in 2024.
**Evidence:** severity 2 refers to SEV = 2; in 2024 refers to RPT_DT LIKE '2024%'; zone name refers to ZN_NM
```sql
SELECT z.ZN_NM FROM LEAK_TKT AS l JOIN DIST_ZONE AS z ON l.ZN_CD = z.ZN_CD WHERE l.SEV = 2 AND l.RPT_DT LIKE '2024%' GROUP BY z.ZN_CD, z.ZN_NM HAVING COUNT(*) >= 10
```
**Gold answer:** `[('Old Town',), ('Market Flats',), ('Southbank',), ('Quarry Rise',)]`

**Review:** 

## q38 · water_utility · moderate
**Q:** What is the total amount due across all bills of suspended accounts?
**Evidence:** suspended refers to STAT = 'S'; amount due refers to AMT_DUE
```sql
SELECT SUM(b.AMT_DUE) FROM BILL_HDR AS b JOIN ACCT_MSTR AS a ON b.ACCT_NO = a.ACCT_NO WHERE a.STAT = 'S'
```
**Gold answer:** `[(34936.89,)]`

**Review:** 

## q39 · water_utility · moderate
**Q:** How many estimated readings were recorded in the first quarter of 2025?
**Evidence:** estimated refers to EST_FLG = 1; first quarter of 2025 refers to RD_DT BETWEEN '2025-01-01' AND '2025-03-31'
```sql
SELECT COUNT(*) FROM MTR_RD WHERE EST_FLG = 1 AND RD_DT BETWEEN '2025-01-01' AND '2025-03-31'
```
**Gold answer:** `[(243,)]`

**Review:** 

## q40 · water_utility · moderate
**Q:** What is the average water pressure of zones with more than 50 leak tickets?
**Evidence:** water pressure refers to PRS_KPA
```sql
SELECT AVG(PRS_KPA) FROM DIST_ZONE WHERE ZN_CD IN (SELECT ZN_CD FROM LEAK_TKT GROUP BY ZN_CD HAVING COUNT(*) > 50)
```
**Gold answer:** `[(458.41999999999996,)]`

**Review:** 

## q41 · water_utility · moderate
**Q:** What is the total amount received in cash for bills of commercial customers?
**Evidence:** in cash refers to CHNL = 'CSH'; amount received refers to PAID_AMT; commercial refers to RS_TYP = 'COM'
```sql
SELECT SUM(p.PAID_AMT) FROM PYMT AS p JOIN BILL_HDR AS b ON p.BILL_ID = b.BILL_ID JOIN ACCT_MSTR AS a ON b.ACCT_NO = a.ACCT_NO WHERE p.CHNL = 'CSH' AND a.RS_TYP = 'COM'
```
**Gold answer:** `[(27423.51,)]`

**Review:** 

## q42 · water_utility · moderate
**Q:** Which customer type has the highest average usage per bill?
**Evidence:** customer type refers to RS_TYP; usage refers to USG_KL
```sql
SELECT a.RS_TYP FROM BILL_HDR AS b JOIN ACCT_MSTR AS a ON b.ACCT_NO = a.ACCT_NO GROUP BY a.RS_TYP ORDER BY AVG(b.USG_KL) DESC LIMIT 1
```
**Gold answer:** `[('IND',)]`

**Review:** 

## q43 · water_utility · moderate
**Q:** How many accounts in Eastmere were opened after 2020?
**Evidence:** Eastmere refers to ZN_NM = 'Eastmere'; opened after 2020 refers to OPEN_DT >= '2021-01-01'
```sql
SELECT COUNT(*) FROM ACCT_MSTR AS a JOIN DIST_ZONE AS z ON a.ZN_CD = z.ZN_CD WHERE z.ZN_NM = 'Eastmere' AND a.OPEN_DT >= '2021-01-01'
```
**Gold answer:** `[(45,)]`

**Review:** 

## q44 · water_utility · moderate
**Q:** Among meters of 40 mm or larger, how many belong to commercial accounts?
**Evidence:** size refers to SZ_MM; commercial refers to RS_TYP = 'COM'
```sql
SELECT COUNT(*) FROM MTR AS m JOIN ACCT_MSTR AS a ON m.ACCT_NO = a.ACCT_NO WHERE m.SZ_MM >= 40 AND a.RS_TYP = 'COM'
```
**Gold answer:** `[(76,)]`

**Review:** 

## q45 · water_utility · moderate
**Q:** List the account numbers and customer names of accounts whose June 2025 meter reading is missing.
**Evidence:** missing reading refers to RD_VAL = 0; June 2025 refers to RD_DT LIKE '2025-06%'
```sql
SELECT DISTINCT a.ACCT_NO, a.CUST_NM FROM MTR_RD AS r JOIN MTR AS m ON r.MTR_ID = m.MTR_ID JOIN ACCT_MSTR AS a ON m.ACCT_NO = a.ACCT_NO WHERE r.RD_VAL = 0 AND r.RD_DT LIKE '2025-06%'
```
**Gold answer:** `[('W00009', 'Quinn Sato'), ('W00033', 'Abara Metals'), ('W00060', 'Sven Rossi'), ('W00072', 'Abara Bakery'), ('W00077', 'Goran Eklund')]` ... (31 rows)

**Review:** 

## q46 · water_utility · moderate
**Q:** How many bills in the Westfold zone had an amount due above 100?
**Evidence:** Westfold refers to ZN_NM = 'Westfold'; amount due refers to AMT_DUE
```sql
SELECT COUNT(*) FROM BILL_HDR AS b JOIN ACCT_MSTR AS a ON b.ACCT_NO = a.ACCT_NO JOIN DIST_ZONE AS z ON a.ZN_CD = z.ZN_CD WHERE z.ZN_NM = 'Westfold' AND b.AMT_DUE > 100
```
**Gold answer:** `[(190,)]`

**Review:** 

## q47 · water_utility · moderate
**Q:** On average, how many days after the due date were late payments made?
**Evidence:** late refers to PAID_DT > DUE_DT; days after the due date = julianday(PAID_DT) - julianday(DUE_DT)
```sql
SELECT AVG(julianday(p.PAID_DT) - julianday(b.DUE_DT)) FROM PYMT AS p JOIN BILL_HDR AS b ON p.BILL_ID = b.BILL_ID WHERE p.PAID_DT > b.DUE_DT
```
**Gold answer:** `[(20.063860667634252,)]`

**Review:** 

## q48 · water_utility · moderate
**Q:** How many residential accounts are in zones with an elevation below 30 metres?
**Evidence:** residential refers to RS_TYP = 'RES'; elevation refers to ELEV_M
```sql
SELECT COUNT(*) FROM ACCT_MSTR AS a JOIN DIST_ZONE AS z ON a.ZN_CD = z.ZN_CD WHERE a.RS_TYP = 'RES' AND z.ELEV_M < 30
```
**Gold answer:** `[(268,)]`

**Review:** 

## q49 · water_utility · challenging
**Q:** What percentage of the bills of residential accounts with the senior discount were paid late or not paid at all?
**Evidence:** residential refers to RS_TYP = 'RES'; senior discount refers to "Senior Disc (Y/N)" = 'Y'; paid late refers to PAID_DT > DUE_DT; not paid at all refers to a bill with no row in PYMT
```sql
SELECT CAST(SUM(CASE WHEN p.PYMT_ID IS NULL OR p.PAID_DT > b.DUE_DT THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(*) FROM BILL_HDR AS b JOIN ACCT_MSTR AS a ON b.ACCT_NO = a.ACCT_NO LEFT JOIN PYMT AS p ON p.BILL_ID = b.BILL_ID WHERE a.RS_TYP = 'RES' AND a."Senior Disc (Y/N)" = 'Y'
```
**Gold answer:** `[(20.26143790849673,)]`

**Review:** 

## q50 · water_utility · challenging
**Q:** How many industrial accounts paid every one of their bills in full and on time?
**Evidence:** industrial refers to RS_TYP = 'IND'; in full refers to PAID_AMT >= AMT_DUE; on time refers to PAID_DT <= DUE_DT; a bill with no row in PYMT was not paid; only accounts with at least one bill count
```sql
SELECT COUNT(*) FROM ACCT_MSTR AS a WHERE a.RS_TYP = 'IND' AND EXISTS (SELECT 1 FROM BILL_HDR AS b WHERE b.ACCT_NO = a.ACCT_NO) AND NOT EXISTS (SELECT 1 FROM BILL_HDR AS b LEFT JOIN PYMT AS p ON p.BILL_ID = b.BILL_ID WHERE b.ACCT_NO = a.ACCT_NO AND (p.PYMT_ID IS NULL OR p.PAID_AMT < b.AMT_DUE OR p.PAID_DT > b.DUE_DT))
```
**Gold answer:** `[(2,)]`

**Review:** 

## q51 · water_utility · challenging
**Q:** What is the total billed water usage of the account that had the highest usage in a single month?
**Evidence:** usage refers to USG_KL; usage in a single month refers to the USG_KL of one bill
```sql
SELECT SUM(USG_KL) FROM BILL_HDR WHERE ACCT_NO = (SELECT ACCT_NO FROM BILL_HDR ORDER BY USG_KL DESC LIMIT 1)
```
**Gold answer:** `[(7579.92,)]`

**Review:** 

## q52 · water_utility · challenging
**Q:** Which zone had the largest increase in the number of leak tickets from 2024 to 2025? Give the zone name.
**Evidence:** increase = number of tickets with RPT_DT LIKE '2025%' minus number with RPT_DT LIKE '2024%'; zone name refers to ZN_NM
```sql
WITH d AS (SELECT ZN_CD, SUM(CASE WHEN RPT_DT LIKE '2025%' THEN 1 ELSE 0 END) - SUM(CASE WHEN RPT_DT LIKE '2024%' THEN 1 ELSE 0 END) AS inc FROM LEAK_TKT GROUP BY ZN_CD) SELECT z.ZN_NM FROM d JOIN DIST_ZONE AS z ON d.ZN_CD = z.ZN_CD WHERE d.inc = (SELECT MAX(inc) FROM d)
```
**Gold answer:** `[('Quarry Rise',)]`

**Review:** 

## q53 · water_utility · challenging
**Q:** For each customer type, what share of the billed amount was actually collected?
**Evidence:** customer type refers to RS_TYP; billed amount refers to AMT_DUE; collected refers to PAID_AMT; share = SUM(PAID_AMT) / SUM(AMT_DUE)
```sql
SELECT a.RS_TYP, SUM(p.PAID_AMT) / SUM(b.AMT_DUE) FROM BILL_HDR AS b JOIN ACCT_MSTR AS a ON b.ACCT_NO = a.ACCT_NO LEFT JOIN PYMT AS p ON p.BILL_ID = b.BILL_ID GROUP BY a.RS_TYP
```
**Gold answer:** `[('COM', 0.8649114278019632), ('IND', 0.8653314350574969), ('RES', 0.8731280963000706)]`

**Review:** 

## q54 · water_utility · challenging
**Q:** How many accounts had their highest monthly usage of the year in August 2025?
**Evidence:** monthly usage refers to USG_KL of a bill; August 2025 refers to PRD = '202508'
```sql
SELECT COUNT(*) FROM BILL_HDR AS b WHERE b.PRD = '202508' AND b.USG_KL = (SELECT MAX(b2.USG_KL) FROM BILL_HDR AS b2 WHERE b2.ACCT_NO = b.ACCT_NO)
```
**Gold answer:** `[(102,)]`

**Review:** 

## q55 · water_utility · challenging
**Q:** How much water did meter 120 actually record between its January and December 2025 readings?
**Evidence:** readings are cumulative, so consumption = RD_VAL of the December reading - RD_VAL of the January reading; January refers to RD_DT LIKE '2025-01%'; December refers to RD_DT LIKE '2025-12%'
```sql
SELECT MAX(CASE WHEN RD_DT LIKE '2025-12%' THEN RD_VAL END) - MAX(CASE WHEN RD_DT LIKE '2025-01%' THEN RD_VAL END) FROM MTR_RD WHERE MTR_ID = 120
```
**Gold answer:** `[(128.5999999999999,)]`

**Review:** 

## q56 · water_utility · challenging
**Q:** Which zone has the highest average estimated loss per leak ticket among tickets resolved within a week?
**Evidence:** estimated loss refers to EST_LOSS_KL; resolved within a week refers to julianday(RSLV_DT) - julianday(RPT_DT) <= 7; zone refers to ZN_NM
```sql
SELECT z.ZN_NM FROM LEAK_TKT AS l JOIN DIST_ZONE AS z ON l.ZN_CD = z.ZN_CD WHERE julianday(l.RSLV_DT) - julianday(l.RPT_DT) <= 7 GROUP BY z.ZN_CD, z.ZN_NM ORDER BY AVG(l.EST_LOSS_KL) DESC LIMIT 1
```
**Gold answer:** `[('Eastmere',)]`

**Review:** 

## q57 · water_utility · challenging
**Q:** How many residential bills had usage that falls in tier 2 of the 2025 residential rate schedule?
**Evidence:** residential refers to RS_TYP = 'RES'; tier 2 refers to TIER = 2; usage falls in a tier when USG_KL >= MIN_KL and USG_KL < MAX_KL of that tier; 2025 rate schedule refers to EFF_YR = 2025
```sql
SELECT COUNT(*) FROM BILL_HDR AS b JOIN ACCT_MSTR AS a ON b.ACCT_NO = a.ACCT_NO JOIN RATE_SCHED AS r ON r.RS_TYP = 'RES' AND r.EFF_YR = 2025 AND r.TIER = 2 WHERE a.RS_TYP = 'RES' AND b.USG_KL >= r.MIN_KL AND b.USG_KL < r.MAX_KL
```
**Gold answer:** `[(3232,)]`

**Review:** 

## q58 · water_utility · challenging
**Q:** What is the difference between the average bill amount of commercial accounts in Old Town and in Market Flats?
**Evidence:** commercial refers to RS_TYP = 'COM'; bill amount refers to AMT_DUE; difference = AVG(AMT_DUE in Old Town) - AVG(AMT_DUE in Market Flats); Old Town and Market Flats refer to ZN_NM
```sql
SELECT AVG(CASE WHEN z.ZN_NM = 'Old Town' THEN b.AMT_DUE END) - AVG(CASE WHEN z.ZN_NM = 'Market Flats' THEN b.AMT_DUE END) FROM BILL_HDR AS b JOIN ACCT_MSTR AS a ON b.ACCT_NO = a.ACCT_NO JOIN DIST_ZONE AS z ON a.ZN_CD = z.ZN_CD WHERE a.RS_TYP = 'COM'
```
**Gold answer:** `[(22.173954365079368,)]`

**Review:** 

## q59 · water_utility · challenging
**Q:** List the names of zones where more than 10 percent of the accounts are closed.
**Evidence:** closed refers to STAT = 'C'; percentage = closed accounts in the zone / all accounts in the zone; zone name refers to ZN_NM
```sql
SELECT z.ZN_NM FROM ACCT_MSTR AS a JOIN DIST_ZONE AS z ON a.ZN_CD = z.ZN_CD GROUP BY z.ZN_CD, z.ZN_NM HAVING CAST(SUM(CASE WHEN a.STAT = 'C' THEN 1 ELSE 0 END) AS REAL) / COUNT(*) > 0.1
```
**Gold answer:** `[('Market Flats',), ('Eastmere',), ('Quarry Rise',)]`

**Review:** 

## q60 · water_utility · challenging
**Q:** Which account has the largest total unpaid balance, and what is that balance?
**Evidence:** unpaid balance of a bill = AMT_DUE - PAID_AMT, or AMT_DUE if the bill has no row in PYMT
```sql
SELECT b.ACCT_NO, SUM(b.AMT_DUE - COALESCE(p.PAID_AMT, 0)) AS bal FROM BILL_HDR AS b LEFT JOIN PYMT AS p ON p.BILL_ID = b.BILL_ID GROUP BY b.ACCT_NO ORDER BY bal DESC LIMIT 1
```
**Gold answer:** `[('W01062', 2527.48)]`

**Review:** 

## q61 · vet_clinic · simple
**Q:** How many cats are registered as patients?
**Evidence:** cat refers to SPC = 'FEL'
```sql
SELECT COUNT(*) FROM PATIENT WHERE SPC = 'FEL'
```
**Gold answer:** `[(453,)]`

**Review:** 

## q62 · vet_clinic · simple
**Q:** How many veterinarians work at the clinics?
**Evidence:** veterinarian refers to ROLE_CD = 'DVM'
```sql
SELECT COUNT(*) FROM STAFF WHERE ROLE_CD = 'DVM'
```
**Gold answer:** `[(12,)]`

**Review:** 

## q63 · vet_clinic · simple
**Q:** How many emergency visits were there in 2025?
**Evidence:** emergency refers to VST_TYP = 'EMG'; in 2025 refers to VST_DT LIKE '2025%'
```sql
SELECT COUNT(*) FROM VISIT WHERE VST_TYP = 'EMG' AND VST_DT LIKE '2025%'
```
**Gold answer:** `[(277,)]`

**Review:** 

## q64 · vet_clinic · simple
**Q:** What is the list fee of a fracture repair?
**Evidence:** list fee refers to BASE_FEE; fracture repair refers to PROC_DESC = 'Fracture repair'
```sql
SELECT BASE_FEE FROM PROC_CAT WHERE PROC_DESC = 'Fracture repair'
```
**Gold answer:** `[(1250.0,)]`

**Review:** 

## q65 · vet_clinic · simple
**Q:** How many owners have no phone number on record?
**Evidence:** no phone number refers to PHN IS NULL
```sql
SELECT COUNT(*) FROM OWNER WHERE PHN IS NULL
```
**Gold answer:** `[(61,)]`

**Review:** 

## q66 · vet_clinic · simple
**Q:** How many patients have no recorded weight?
**Evidence:** a weight that was not recorded is stored as WT_KG = 0
```sql
SELECT COUNT(*) FROM PATIENT WHERE WT_KG = 0
```
**Gold answer:** `[(68,)]`

**Review:** 

## q67 · vet_clinic · simple
**Q:** How many spayed female dogs are there?
**Evidence:** spayed female refers to SEX_CD = 'FS'; dog refers to SPC = 'CAN'
```sql
SELECT COUNT(*) FROM PATIENT WHERE SEX_CD = 'FS' AND SPC = 'CAN'
```
**Gold answer:** `[(171,)]`

**Review:** 

## q68 · vet_clinic · simple
**Q:** How many invoices remain unpaid?
**Evidence:** unpaid refers to PAID = 0
```sql
SELECT COUNT(*) FROM INV WHERE PAID = 0
```
**Gold answer:** `[(585,)]`

**Review:** 

## q69 · vet_clinic · simple
**Q:** What is the average weight of rabbits, excluding rabbits without a recorded weight?
**Evidence:** rabbit refers to SPC = 'LAG'; weight refers to WT_KG; a weight that was not recorded is stored as WT_KG = 0
```sql
SELECT AVG(WT_KG) FROM PATIENT WHERE SPC = 'LAG' AND WT_KG > 0
```
**Gold answer:** `[(2.386585365853658,)]`

**Review:** 

## q70 · vet_clinic · simple
**Q:** Which clinic site opened most recently? Give its name.
**Evidence:** opened refers to OPEN_YR; name refers to SITE_NM
```sql
SELECT SITE_NM FROM CLINIC_SITE WHERE OPEN_YR = (SELECT MAX(OPEN_YR) FROM CLINIC_SITE)
```
**Gold answer:** `[('Meadowlark Veterinary',)]`

**Review:** 

## q71 · vet_clinic · simple
**Q:** How many prescriptions of Meloxicam were written?
**Evidence:** Meloxicam refers to DRUG_NM = 'Meloxicam'
```sql
SELECT COUNT(*) FROM RX WHERE DRUG_NM = 'Meloxicam'
```
**Gold answer:** `[(377,)]`

**Review:** 

## q72 · vet_clinic · simple
**Q:** How many owners live in Ashby?
**Evidence:** live in Ashby refers to CITY = 'Ashby'
```sql
SELECT COUNT(*) FROM OWNER WHERE CITY = 'Ashby'
```
**Gold answer:** `[(334,)]`

**Review:** 

## q73 · vet_clinic · simple
**Q:** What is the longest recorded waiting time of a visit?
**Evidence:** waiting time refers to "Wait (min)"
```sql
SELECT MAX("Wait (min)") FROM VISIT
```
**Gold answer:** `[(180,)]`

**Review:** 

## q74 · vet_clinic · simple
**Q:** How many surgical procedures are in the procedure catalogue?
**Evidence:** surgical refers to CAT = 'SURG'
```sql
SELECT COUNT(*) FROM PROC_CAT WHERE CAT = 'SURG'
```
**Gold answer:** `[(3,)]`

**Review:** 

## q75 · vet_clinic · simple
**Q:** How many invoices received a 10 percent discount?
**Evidence:** discount refers to DISC_PCT
```sql
SELECT COUNT(*) FROM INV WHERE DISC_PCT = 10
```
**Gold answer:** `[(1134,)]`

**Review:** 

## q76 · vet_clinic · simple
**Q:** How many visits were follow-ups?
**Evidence:** follow-up refers to VST_TYP = 'FUP'
```sql
SELECT COUNT(*) FROM VISIT WHERE VST_TYP = 'FUP'
```
**Gold answer:** `[(873,)]`

**Review:** 

## q77 · vet_clinic · simple
**Q:** How many patients are Labradors?
**Evidence:** Labrador refers to BRD = 'Labrador'
```sql
SELECT COUNT(*) FROM PATIENT WHERE BRD = 'Labrador'
```
**Gold answer:** `[(127,)]`

**Review:** 

## q78 · vet_clinic · simple
**Q:** How many staff members were hired before 2015?
**Evidence:** hired before 2015 refers to HIRE_DT < '2015-01-01'
```sql
SELECT COUNT(*) FROM STAFF WHERE HIRE_DT < '2015-01-01'
```
**Gold answer:** `[(13,)]`

**Review:** 

## q79 · vet_clinic · moderate
**Q:** How many visits did cats make to Pinecrest Vet?
**Evidence:** cat refers to SPC = 'FEL'; Pinecrest Vet refers to SITE_NM = 'Pinecrest Vet'
```sql
SELECT COUNT(*) FROM VISIT AS v JOIN PATIENT AS p ON v.PT_ID = p.PT_ID JOIN CLINIC_SITE AS s ON v.SITE_ID = s.SITE_ID WHERE p.SPC = 'FEL' AND s.SITE_NM = 'Pinecrest Vet'
```
**Gold answer:** `[(857,)]`

**Review:** 

## q80 · vet_clinic · moderate
**Q:** What is the average waiting time of emergency visits at Riverside Animal Care?
**Evidence:** emergency refers to VST_TYP = 'EMG'; waiting time refers to "Wait (min)"; Riverside Animal Care refers to SITE_NM = 'Riverside Animal Care'
```sql
SELECT AVG(v."Wait (min)") FROM VISIT AS v JOIN CLINIC_SITE AS s ON v.SITE_ID = s.SITE_ID WHERE v.VST_TYP = 'EMG' AND s.SITE_NM = 'Riverside Animal Care'
```
**Gold answer:** `[(99.57142857142857,)]`

**Review:** 

## q81 · vet_clinic · moderate
**Q:** List the IDs and names of owners who have more than 4 pets.
**Evidence:** pets refers to rows in PATIENT with the owner's OWN_ID; name refers to OWN_NM
```sql
SELECT o.OWN_ID, o.OWN_NM FROM OWNER AS o JOIN PATIENT AS p ON p.OWN_ID = o.OWN_ID GROUP BY o.OWN_ID, o.OWN_NM HAVING COUNT(*) > 4
```
**Gold answer:** `[(18, 'Wen Tanaka'), (38, 'Vera Farouk'), (50, 'Dara Okafor'), (89, 'Fatima Quispe'), (105, 'Omar Farouk')]` ... (15 rows)

**Review:** 

## q82 · vet_clinic · moderate
**Q:** What is the total amount invoiced for visits in March 2025?
**Evidence:** amount invoiced refers to TOT_AMT; visits in March 2025 refers to VST_DT LIKE '2025-03%'
```sql
SELECT SUM(i.TOT_AMT) FROM INV AS i JOIN VISIT AS v ON i.VST_ID = v.VST_ID WHERE v.VST_DT LIKE '2025-03%'
```
**Gold answer:** `[(59090.59,)]`

**Review:** 

## q83 · vet_clinic · moderate
**Q:** How many different dogs received a rabies vaccine?
**Evidence:** dog refers to SPC = 'CAN'; rabies vaccine refers to PROC_DESC = 'Rabies vaccine'
```sql
SELECT COUNT(DISTINCT p.PT_ID) FROM PATIENT AS p JOIN VISIT AS v ON v.PT_ID = p.PT_ID JOIN VISIT_PROC AS vp ON vp.VST_ID = v.VST_ID JOIN PROC_CAT AS pc ON pc.PROC_CD = vp.PROC_CD WHERE p.SPC = 'CAN' AND pc.PROC_DESC = 'Rabies vaccine'
```
**Gold answer:** `[(333,)]`

**Review:** 

## q84 · vet_clinic · moderate
**Q:** Which procedure was performed most often during emergency visits? Give its description.
**Evidence:** emergency refers to VST_TYP = 'EMG'; description refers to PROC_DESC
```sql
SELECT pc.PROC_DESC FROM VISIT_PROC AS vp JOIN VISIT AS v ON vp.VST_ID = v.VST_ID JOIN PROC_CAT AS pc ON pc.PROC_CD = vp.PROC_CD WHERE v.VST_TYP = 'EMG' GROUP BY pc.PROC_CD, pc.PROC_DESC ORDER BY COUNT(*) DESC LIMIT 1
```
**Gold answer:** `[('Emergency exam',)]`

**Review:** 

## q85 · vet_clinic · moderate
**Q:** What is the average number of procedures per wellness visit?
**Evidence:** wellness refers to VST_TYP = 'WEL'; procedures of a visit are its rows in VISIT_PROC
```sql
SELECT CAST(COUNT(vp.PROC_CD) AS REAL) / COUNT(DISTINCT v.VST_ID) FROM VISIT AS v LEFT JOIN VISIT_PROC AS vp ON vp.VST_ID = v.VST_ID WHERE v.VST_TYP = 'WEL'
```
**Gold answer:** `[(2.10080971659919,)]`

**Review:** 

## q86 · vet_clinic · moderate
**Q:** How many visits were never invoiced?
**Evidence:** a visit was invoiced if it has a row in INV
```sql
SELECT COUNT(*) FROM VISIT AS v WHERE NOT EXISTS (SELECT 1 FROM INV AS i WHERE i.VST_ID = v.VST_ID)
```
**Gold answer:** `[(180,)]`

**Review:** 

## q87 · vet_clinic · moderate
**Q:** For each species, how many visits were made in 2024?
**Evidence:** species refers to SPC; in 2024 refers to VST_DT LIKE '2024%'
```sql
SELECT p.SPC, COUNT(*) FROM VISIT AS v JOIN PATIENT AS p ON v.PT_ID = p.PT_ID WHERE v.VST_DT LIKE '2024%' GROUP BY p.SPC
```
**Gold answer:** `[('AVI', 147), ('CAN', 1677), ('FEL', 1005), ('LAG', 220)]`

**Review:** 

## q88 · vet_clinic · moderate
**Q:** What is the total revenue from surgical procedures at Harborview Pet Clinic?
**Evidence:** revenue from a procedure refers to FEE_CHG; surgical refers to CAT = 'SURG'; Harborview Pet Clinic refers to SITE_NM
```sql
SELECT SUM(vp.FEE_CHG) FROM VISIT_PROC AS vp JOIN PROC_CAT AS pc ON pc.PROC_CD = vp.PROC_CD JOIN VISIT AS v ON v.VST_ID = vp.VST_ID JOIN CLINIC_SITE AS s ON s.SITE_ID = v.SITE_ID WHERE pc.CAT = 'SURG' AND s.SITE_NM = 'Harborview Pet Clinic'
```
**Gold answer:** `[(115263.0,)]`

**Review:** 

## q89 · vet_clinic · moderate
**Q:** How many procedures were charged above their list fee?
**Evidence:** charged amount refers to FEE_CHG; list fee for a procedure line = BASE_FEE * QTY
```sql
SELECT COUNT(*) FROM VISIT_PROC AS vp JOIN PROC_CAT AS pc ON pc.PROC_CD = vp.PROC_CD WHERE vp.FEE_CHG > pc.BASE_FEE * vp.QTY
```
**Gold answer:** `[(2487,)]`

**Review:** 

## q90 · vet_clinic · moderate
**Q:** Which veterinarian handled the most visits? Give the first and last name.
**Evidence:** the veterinarian who handled a visit is the STAFF row with the visit's STF_ID; first and last name refer to F_NM and L_NM
```sql
SELECT s.F_NM, s.L_NM FROM VISIT AS v JOIN STAFF AS s ON v.STF_ID = s.STF_ID GROUP BY s.STF_ID, s.F_NM, s.L_NM HAVING COUNT(*) = (SELECT MAX(c) FROM (SELECT COUNT(*) AS c FROM VISIT GROUP BY STF_ID))
```
**Gold answer:** `[('Dara', 'Sato')]`

**Review:** 

## q91 · vet_clinic · moderate
**Q:** How many patients were prescribed medication at more than one visit?
**Evidence:** prescribed medication at a visit refers to a row in RX for that visit
```sql
SELECT COUNT(*) FROM (SELECT v.PT_ID FROM RX AS r JOIN VISIT AS v ON r.VST_ID = v.VST_ID GROUP BY v.PT_ID HAVING COUNT(DISTINCT v.VST_ID) > 1)
```
**Gold answer:** `[(520,)]`

**Review:** 

## q92 · vet_clinic · moderate
**Q:** What is the average weight of the cats seen in emergency visits, excluding cats without a recorded weight?
**Evidence:** cat refers to SPC = 'FEL'; emergency refers to VST_TYP = 'EMG'; a weight that was not recorded is stored as WT_KG = 0
```sql
SELECT AVG(WT_KG) FROM PATIENT WHERE SPC = 'FEL' AND WT_KG > 0 AND PT_ID IN (SELECT PT_ID FROM VISIT WHERE VST_TYP = 'EMG')
```
**Gold answer:** `[(5.050979020979021,)]`

**Review:** 

## q93 · vet_clinic · moderate
**Q:** How many owners registered in 2020 have a pet that visited in 2025?
**Evidence:** registered in 2020 refers to REG_DT LIKE '2020%'; visited in 2025 refers to VST_DT LIKE '2025%'
```sql
SELECT COUNT(DISTINCT o.OWN_ID) FROM OWNER AS o JOIN PATIENT AS p ON p.OWN_ID = o.OWN_ID JOIN VISIT AS v ON v.PT_ID = p.PT_ID WHERE o.REG_DT LIKE '2020%' AND v.VST_DT LIKE '2025%'
```
**Gold answer:** `[(53,)]`

**Review:** 

## q94 · vet_clinic · moderate
**Q:** What percentage of invoices have been paid?
**Evidence:** paid refers to PAID = 1; percentage = COUNT(PAID = 1) * 100 / COUNT(*)
```sql
SELECT CAST(SUM(CASE WHEN PAID = 1 THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(*) FROM INV
```
**Gold answer:** `[(89.94845360824742,)]`

**Review:** 

## q95 · vet_clinic · moderate
**Q:** List the descriptions of procedures that were performed fewer than 300 times in total.
**Evidence:** description refers to PROC_DESC; a procedure is performed once per row in VISIT_PROC
```sql
SELECT pc.PROC_DESC FROM PROC_CAT AS pc LEFT JOIN VISIT_PROC AS vp ON vp.PROC_CD = pc.PROC_CD GROUP BY pc.PROC_CD, pc.PROC_DESC HAVING COUNT(vp.PROC_CD) < 300
```
**Gold answer:** `[('Spay/neuter',), ('Mass removal',), ('Fracture repair',), ('Fluid therapy',), ('Dental cleaning',)]`

**Review:** 

## q96 · vet_clinic · moderate
**Q:** How many visits included both a blood panel and a radiograph?
**Evidence:** blood panel refers to PROC_DESC = 'Blood panel'; radiograph refers to PROC_DESC = 'Radiograph'
```sql
SELECT COUNT(*) FROM (SELECT vp.VST_ID FROM VISIT_PROC AS vp JOIN PROC_CAT AS pc ON pc.PROC_CD = vp.PROC_CD WHERE pc.PROC_DESC = 'Blood panel' INTERSECT SELECT vp.VST_ID FROM VISIT_PROC AS vp JOIN PROC_CAT AS pc ON pc.PROC_CD = vp.PROC_CD WHERE pc.PROC_DESC = 'Radiograph')
```
**Gold answer:** `[(121,)]`

**Review:** 

## q97 · vet_clinic · moderate
**Q:** Which city has the most owners of birds?
**Evidence:** bird refers to SPC = 'AVI'; city refers to the owner's CITY; count each owner once
```sql
SELECT o.CITY FROM OWNER AS o JOIN PATIENT AS p ON p.OWN_ID = o.OWN_ID WHERE p.SPC = 'AVI' GROUP BY o.CITY HAVING COUNT(DISTINCT o.OWN_ID) = (SELECT MAX(c) FROM (SELECT COUNT(DISTINCT o2.OWN_ID) AS c FROM OWNER AS o2 JOIN PATIENT AS p2 ON p2.OWN_ID = o2.OWN_ID WHERE p2.SPC = 'AVI' GROUP BY o2.CITY))
```
**Gold answer:** `[('Ashby',)]`

**Review:** 

## q98 · vet_clinic · moderate
**Q:** How many veterinary technicians work at the clinic sites in Lowmoor?
**Evidence:** veterinary technician refers to ROLE_CD = 'VT'; clinic sites in Lowmoor refers to CLINIC_SITE.CITY = 'Lowmoor'
```sql
SELECT COUNT(*) FROM STAFF AS st JOIN CLINIC_SITE AS s ON st.SITE_ID = s.SITE_ID WHERE st.ROLE_CD = 'VT' AND s.CITY = 'Lowmoor'
```
**Gold answer:** `[(11,)]`

**Review:** 

## q99 · vet_clinic · moderate
**Q:** What is the average waiting time for each visit type?
**Evidence:** waiting time refers to "Wait (min)"; visit type refers to VST_TYP
```sql
SELECT VST_TYP, AVG("Wait (min)") FROM VISIT GROUP BY VST_TYP
```
**Gold answer:** `[('EMG', 101.21284403669725), ('FUP', 23.42289156626506), ('SICK', 22.460309535696457), ('WEL', 23.207142857142856)]`

**Review:** 

## q100 · vet_clinic · moderate
**Q:** How many patients born before 2016 had a sick visit in 2025?
**Evidence:** born before 2016 refers to DOB < '2016-01-01'; sick visit refers to VST_TYP = 'SICK'; in 2025 refers to VST_DT LIKE '2025%'
```sql
SELECT COUNT(DISTINCT p.PT_ID) FROM PATIENT AS p JOIN VISIT AS v ON v.PT_ID = p.PT_ID WHERE p.DOB < '2016-01-01' AND v.VST_TYP = 'SICK' AND v.VST_DT LIKE '2025%'
```
**Gold answer:** `[(338,)]`

**Review:** 

## q101 · vet_clinic · moderate
**Q:** What was the total quantity of fluid therapy given in 2024?
**Evidence:** fluid therapy refers to PROC_DESC = 'Fluid therapy'; quantity refers to QTY; in 2024 refers to VST_DT LIKE '2024%'
```sql
SELECT SUM(vp.QTY) FROM VISIT_PROC AS vp JOIN PROC_CAT AS pc ON pc.PROC_CD = vp.PROC_CD JOIN VISIT AS v ON v.VST_ID = vp.VST_ID WHERE pc.PROC_DESC = 'Fluid therapy' AND v.VST_DT LIKE '2024%'
```
**Gold answer:** `[(76,)]`

**Review:** 

## q102 · vet_clinic · moderate
**Q:** For each clinic site, how many unpaid invoices are there? Give the site name and the count.
**Evidence:** unpaid refers to PAID = 0; site name refers to SITE_NM
```sql
SELECT s.SITE_NM, COUNT(*) FROM INV AS i JOIN VISIT AS v ON i.VST_ID = v.VST_ID JOIN CLINIC_SITE AS s ON s.SITE_ID = v.SITE_ID WHERE i.PAID = 0 GROUP BY s.SITE_ID, s.SITE_NM
```
**Gold answer:** `[('Riverside Animal Care', 41), ('Pinecrest Vet', 241), ('Harborview Pet Clinic', 210), ('Meadowlark Veterinary', 93)]`

**Review:** 

## q103 · vet_clinic · moderate
**Q:** How many 14-day prescriptions were written for dogs?
**Evidence:** 14-day refers to DAYS = 14; dog refers to SPC = 'CAN'
```sql
SELECT COUNT(*) FROM RX AS r JOIN VISIT AS v ON r.VST_ID = v.VST_ID JOIN PATIENT AS p ON v.PT_ID = p.PT_ID WHERE r.DAYS = 14 AND p.SPC = 'CAN'
```
**Gold answer:** `[(242,)]`

**Review:** 

## q104 · vet_clinic · moderate
**Q:** What is the average invoice total of emergency visits and of wellness visits?
**Evidence:** invoice total refers to TOT_AMT; emergency refers to VST_TYP = 'EMG'; wellness refers to VST_TYP = 'WEL'
```sql
SELECT AVG(CASE WHEN v.VST_TYP = 'EMG' THEN i.TOT_AMT END), AVG(CASE WHEN v.VST_TYP = 'WEL' THEN i.TOT_AMT END) FROM INV AS i JOIN VISIT AS v ON i.VST_ID = v.VST_ID
```
**Gold answer:** `[(613.3801303538175, 131.12214644351465)]`

**Review:** 

## q105 · vet_clinic · moderate
**Q:** How many neutered male cats had a dental cleaning?
**Evidence:** neutered male refers to SEX_CD = 'MN'; cat refers to SPC = 'FEL'; dental cleaning refers to PROC_DESC = 'Dental cleaning'
```sql
SELECT COUNT(DISTINCT p.PT_ID) FROM PATIENT AS p JOIN VISIT AS v ON v.PT_ID = p.PT_ID JOIN VISIT_PROC AS vp ON vp.VST_ID = v.VST_ID JOIN PROC_CAT AS pc ON pc.PROC_CD = vp.PROC_CD WHERE p.SEX_CD = 'MN' AND p.SPC = 'FEL' AND pc.PROC_DESC = 'Dental cleaning'
```
**Gold answer:** `[(19,)]`

**Review:** 

## q106 · vet_clinic · moderate
**Q:** Which drug was prescribed most often at Riverside Animal Care?
**Evidence:** drug refers to DRUG_NM; Riverside Animal Care refers to SITE_NM = 'Riverside Animal Care'
```sql
SELECT r.DRUG_NM FROM RX AS r JOIN VISIT AS v ON r.VST_ID = v.VST_ID JOIN CLINIC_SITE AS s ON s.SITE_ID = v.SITE_ID WHERE s.SITE_NM = 'Riverside Animal Care' GROUP BY r.DRUG_NM HAVING COUNT(*) = (SELECT MAX(c) FROM (SELECT COUNT(*) AS c FROM RX AS r2 JOIN VISIT AS v2 ON r2.VST_ID = v2.VST_ID JOIN CLINIC_SITE AS s2 ON s2.SITE_ID = v2.SITE_ID WHERE s2.SITE_NM = 'Riverside Animal Care' GROUP BY r2.DRUG_NM))
```
**Gold answer:** `[('Meloxicam',)]`

**Review:** 

## q107 · vet_clinic · moderate
**Q:** How many owners have pets of more than one species?
**Evidence:** species refers to SPC
```sql
SELECT COUNT(*) FROM (SELECT OWN_ID FROM PATIENT GROUP BY OWN_ID HAVING COUNT(DISTINCT SPC) > 1)
```
**Gold answer:** `[(268,)]`

**Review:** 

## q108 · vet_clinic · moderate
**Q:** What was the total amount charged for vaccines in 2025?
**Evidence:** vaccine refers to CAT = 'VAX'; amount charged refers to FEE_CHG; in 2025 refers to VST_DT LIKE '2025%'
```sql
SELECT SUM(vp.FEE_CHG) FROM VISIT_PROC AS vp JOIN PROC_CAT AS pc ON pc.PROC_CD = vp.PROC_CD JOIN VISIT AS v ON v.VST_ID = vp.VST_ID WHERE pc.CAT = 'VAX' AND v.VST_DT LIKE '2025%'
```
**Gold answer:** `[(27331.2,)]`

**Review:** 

## q109 · vet_clinic · challenging
**Q:** What was the total discount given on invoices issued in 2025?
**Evidence:** TOT_AMT is the amount after the discount; discount amount = TOT_AMT * DISC_PCT / (100 - DISC_PCT); issued in 2025 refers to INV_DT LIKE '2025%'
```sql
SELECT SUM(TOT_AMT * DISC_PCT / (100 - DISC_PCT)) FROM INV WHERE INV_DT LIKE '2025%'
```
**Gold answer:** `[(15876.555789473685,)]`

**Review:** 

## q110 · vet_clinic · challenging
**Q:** Which veterinarian generated the highest total invoiced amount for visits in 2025? Give the first and last name.
**Evidence:** the veterinarian of a visit is the STAFF row with the visit's STF_ID; invoiced amount refers to TOT_AMT; in 2025 refers to VST_DT LIKE '2025%'
```sql
SELECT s.F_NM, s.L_NM FROM INV AS i JOIN VISIT AS v ON i.VST_ID = v.VST_ID JOIN STAFF AS s ON s.STF_ID = v.STF_ID WHERE v.VST_DT LIKE '2025%' GROUP BY s.STF_ID, s.F_NM, s.L_NM ORDER BY SUM(i.TOT_AMT) DESC LIMIT 1
```
**Gold answer:** `[('Lena', 'Kaur')]`

**Review:** 

## q111 · vet_clinic · challenging
**Q:** What percentage of the emergency visits of dogs included a radiograph?
**Evidence:** dog refers to SPC = 'CAN'; emergency refers to VST_TYP = 'EMG'; radiograph refers to PROC_DESC = 'Radiograph'; percentage = visits with a radiograph * 100 / all emergency visits of dogs
```sql
SELECT CAST(SUM(CASE WHEN EXISTS (SELECT 1 FROM VISIT_PROC AS vp JOIN PROC_CAT AS pc ON pc.PROC_CD = vp.PROC_CD WHERE vp.VST_ID = v.VST_ID AND pc.PROC_DESC = 'Radiograph') THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(*) FROM VISIT AS v JOIN PATIENT AS p ON v.PT_ID = p.PT_ID WHERE p.SPC = 'CAN' AND v.VST_TYP = 'EMG'
```
**Gold answer:** `[(24.193548387096776,)]`

**Review:** 

## q112 · vet_clinic · challenging
**Q:** For each species, what is the average invoiced amount per visit, counting visits without an invoice as zero?
**Evidence:** species refers to SPC; invoiced amount refers to TOT_AMT; a visit without a row in INV counts as 0
```sql
SELECT p.SPC, AVG(COALESCE(i.TOT_AMT, 0)) FROM VISIT AS v JOIN PATIENT AS p ON v.PT_ID = p.PT_ID LEFT JOIN INV AS i ON i.VST_ID = v.VST_ID GROUP BY p.SPC
```
**Gold answer:** `[('AVI', 178.1154642857143), ('CAN', 177.81694520133212), ('FEL', 182.37044500000002), ('LAG', 184.35002398081537)]`

**Review:** 

## q113 · vet_clinic · challenging
**Q:** How many patients visited at least once in every quarter of 2025?
**Evidence:** in 2025 refers to VST_DT LIKE '2025%'; the quarter of a visit is determined by the month of VST_DT (months 1-3, 4-6, 7-9, 10-12)
```sql
SELECT COUNT(*) FROM (SELECT PT_ID FROM VISIT WHERE VST_DT LIKE '2025%' GROUP BY PT_ID HAVING COUNT(DISTINCT (CAST(substr(VST_DT, 6, 2) AS INTEGER) + 2) / 3) = 4)
```
**Gold answer:** `[(56,)]`

**Review:** 

## q114 · vet_clinic · challenging
**Q:** Which clinic site had the largest increase in the number of visits from 2024 to 2025? Give the site name.
**Evidence:** increase = visits with VST_DT LIKE '2025%' minus visits with VST_DT LIKE '2024%'; site name refers to SITE_NM
```sql
WITH d AS (SELECT SITE_ID, SUM(CASE WHEN VST_DT LIKE '2025%' THEN 1 ELSE 0 END) - SUM(CASE WHEN VST_DT LIKE '2024%' THEN 1 ELSE 0 END) AS inc FROM VISIT GROUP BY SITE_ID) SELECT s.SITE_NM FROM d JOIN CLINIC_SITE AS s ON s.SITE_ID = d.SITE_ID WHERE d.inc = (SELECT MAX(inc) FROM d)
```
**Gold answer:** `[('Meadowlark Veterinary',)]`

**Review:** 

## q115 · vet_clinic · challenging
**Q:** Among owners living in Kelton, who spent the most on invoices? Give the owner name and the total.
**Evidence:** living in Kelton refers to OWNER.CITY = 'Kelton'; spent refers to SUM(TOT_AMT); owner name refers to OWN_NM
```sql
SELECT o.OWN_NM, SUM(i.TOT_AMT) AS total FROM OWNER AS o JOIN PATIENT AS p ON p.OWN_ID = o.OWN_ID JOIN VISIT AS v ON v.PT_ID = p.PT_ID JOIN INV AS i ON i.VST_ID = v.VST_ID WHERE o.CITY = 'Kelton' GROUP BY o.OWN_ID, o.OWN_NM ORDER BY total DESC LIMIT 1
```
**Gold answer:** `[('Wen Abara', 9004.49)]`

**Review:** 

## q116 · vet_clinic · challenging
**Q:** For patients with at least two visits, what is the average number of days between their first and second visit?
**Evidence:** visits are ordered by VST_DT, then VST_ID; days between visits = julianday(second VST_DT) - julianday(first VST_DT)
```sql
WITH r AS (SELECT PT_ID, VST_DT, ROW_NUMBER() OVER (PARTITION BY PT_ID ORDER BY VST_DT, VST_ID) AS rn FROM VISIT) SELECT AVG(julianday(b.VST_DT) - julianday(a.VST_DT)) FROM r AS a JOIN r AS b ON a.PT_ID = b.PT_ID AND a.rn = 1 AND b.rn = 2
```
**Gold answer:** `[(141.9056603773585,)]`

**Review:** 

## q117 · vet_clinic · challenging
**Q:** For each clinic site, what share of its procedure revenue came from surgical procedures?
**Evidence:** procedure revenue refers to FEE_CHG; surgical refers to CAT = 'SURG'; share = surgical revenue / all procedure revenue; site refers to SITE_NM
```sql
SELECT s.SITE_NM, SUM(CASE WHEN pc.CAT = 'SURG' THEN vp.FEE_CHG ELSE 0 END) / SUM(vp.FEE_CHG) FROM VISIT_PROC AS vp JOIN PROC_CAT AS pc ON pc.PROC_CD = vp.PROC_CD JOIN VISIT AS v ON v.VST_ID = vp.VST_ID JOIN CLINIC_SITE AS s ON s.SITE_ID = v.SITE_ID GROUP BY s.SITE_ID, s.SITE_NM
```
**Gold answer:** `[('Riverside Animal Care', 0.21137870378115864), ('Pinecrest Vet', 0.2119682564074234), ('Harborview Pet Clinic', 0.2877952377444891), ('Meadowlark Veterinary', 0.23574105538114354)]`

**Review:** 

## q118 · vet_clinic · challenging
**Q:** How many cats that had a spay/neuter procedure are still recorded with a non-desexed sex code?
**Evidence:** cat refers to SPC = 'FEL'; spay/neuter refers to PROC_DESC = 'Spay/neuter'; non-desexed sex codes are SEX_CD IN ('M', 'F')
```sql
SELECT COUNT(DISTINCT p.PT_ID) FROM PATIENT AS p JOIN VISIT AS v ON v.PT_ID = p.PT_ID JOIN VISIT_PROC AS vp ON vp.VST_ID = v.VST_ID JOIN PROC_CAT AS pc ON pc.PROC_CD = vp.PROC_CD WHERE p.SPC = 'FEL' AND pc.PROC_DESC = 'Spay/neuter' AND p.SEX_CD IN ('M', 'F')
```
**Gold answer:** `[(17,)]`

**Review:** 

## q119 · vet_clinic · challenging
**Q:** List the first and last names of veterinarians whose average emergency waiting time is above the overall average emergency waiting time.
**Evidence:** the veterinarian of a visit is the STAFF row with the visit's STF_ID; emergency refers to VST_TYP = 'EMG'; waiting time refers to "Wait (min)"
```sql
SELECT s.F_NM, s.L_NM FROM VISIT AS v JOIN STAFF AS s ON s.STF_ID = v.STF_ID WHERE v.VST_TYP = 'EMG' GROUP BY s.STF_ID, s.F_NM, s.L_NM HAVING AVG(v."Wait (min)") > (SELECT AVG("Wait (min)") FROM VISIT WHERE VST_TYP = 'EMG')
```
**Gold answer:** `[('Marco', 'Lindqvist'), ('Ben', 'Abara'), ('Sven', 'Eklund'), ('Dara', 'Sato'), ('Chen', 'Lindqvist')]` ... (7 rows)

**Review:** 

## q120 · vet_clinic · challenging
**Q:** What is the average weight of dogs that were prescribed Amoxicillin, and of dogs that were never prescribed any medication? Exclude dogs without a recorded weight.
**Evidence:** dog refers to SPC = 'CAN'; Amoxicillin refers to DRUG_NM = 'Amoxicillin'; prescribed medication refers to a row in RX for one of the dog's visits; a weight that was not recorded is stored as WT_KG = 0
```sql
SELECT (SELECT AVG(WT_KG) FROM PATIENT WHERE SPC = 'CAN' AND WT_KG > 0 AND PT_ID IN (SELECT v.PT_ID FROM RX AS r JOIN VISIT AS v ON r.VST_ID = v.VST_ID WHERE r.DRUG_NM = 'Amoxicillin')), (SELECT AVG(WT_KG) FROM PATIENT WHERE SPC = 'CAN' AND WT_KG > 0 AND PT_ID NOT IN (SELECT v.PT_ID FROM RX AS r JOIN VISIT AS v ON r.VST_ID = v.VST_ID))
```
**Gold answer:** `[(23.114662576687117, 23.81409356725146)]`

**Review:** 
