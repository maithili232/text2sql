"""
BIRD-like synthetic control databases for RQ3 (schema-anonymization probe).

The first synthetic set (dev/synthetic) is small and clean (GPT-4o baseline 93% vs ~71% on
BIRD), so a larger anonymization drop on BIRD could reflect schema difficulty rather than
memorization. These two databases are built to resemble BIRD's: 8-9 tables, abbreviated /
cryptic identifiers (incl. one with spaces and parentheses), coded categorical values,
NULLs, zero-as-missing sentinels, and the kind of data quirks BIRD evidence hints explain.

Domains are invented (municipal water utility; veterinary clinic network), so no model can
have seen these schemas or data. Fully deterministic (fixed seed).

Run once from the repo root:  python dev/synthetic_hard/build_databases.py
Layout matches BIRD:  dev/synthetic_hard/databases/<db_id>/<db_id>.sqlite
"""

from __future__ import annotations

import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

SEED = 20261216
HERE = Path(__file__).resolve().parent
DB_DIR = HERE / "databases"

FIRST = ["Ana", "Ben", "Chen", "Dara", "Eli", "Fatima", "Goran", "Hana", "Ivan", "Jia", "Kofi", "Lena",
         "Marco", "Nadia", "Omar", "Priya", "Quinn", "Rosa", "Sven", "Tara", "Umar", "Vera", "Wen", "Yusuf"]
LAST = ["Abara", "Brandt", "Castro", "Dimitrov", "Eklund", "Farouk", "Gallo", "Haddad", "Ito", "Jensen",
        "Kaur", "Lindqvist", "Mbeki", "Novak", "Okafor", "Petrov", "Quispe", "Rossi", "Sato", "Tanaka"]


def _fresh(db_id: str) -> sqlite3.Connection:
    path = DB_DIR / db_id / f"{db_id}.sqlite"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    return sqlite3.connect(path)


def _d(d: date) -> str:
    return d.isoformat()


# ---------------------------------------------------------------------------
# water_utility
# ---------------------------------------------------------------------------

def build_water_utility(rng: random.Random) -> None:
    conn = _fresh("water_utility")
    conn.executescript("""
        CREATE TABLE DIST_ZONE (ZN_CD TEXT PRIMARY KEY, ZN_NM TEXT, PRS_KPA REAL, ELEV_M INTEGER);
        CREATE TABLE RATE_SCHED (RS_ID INTEGER PRIMARY KEY, RS_TYP TEXT, TIER INTEGER, MIN_KL REAL,
                                 MAX_KL REAL, RATE_PER_KL REAL, EFF_YR INTEGER);
        CREATE TABLE ACCT_MSTR (ACCT_NO TEXT PRIMARY KEY, CUST_NM TEXT, RS_TYP TEXT,
                                ZN_CD TEXT REFERENCES DIST_ZONE(ZN_CD), OPEN_DT TEXT, CLS_DT TEXT,
                                STAT TEXT, "Senior Disc (Y/N)" TEXT);
        CREATE TABLE MTR (MTR_ID INTEGER PRIMARY KEY, ACCT_NO TEXT REFERENCES ACCT_MSTR(ACCT_NO),
                          INST_DT TEXT, SZ_MM INTEGER, MFR TEXT);
        CREATE TABLE MTR_RD (RD_ID INTEGER PRIMARY KEY, MTR_ID INTEGER REFERENCES MTR(MTR_ID),
                             RD_DT TEXT, RD_VAL REAL, EST_FLG INTEGER);
        CREATE TABLE BILL_HDR (BILL_ID INTEGER PRIMARY KEY, ACCT_NO TEXT REFERENCES ACCT_MSTR(ACCT_NO),
                               PRD TEXT, USG_KL REAL, AMT_DUE REAL, DUE_DT TEXT);
        CREATE TABLE PYMT (PYMT_ID INTEGER PRIMARY KEY, BILL_ID INTEGER REFERENCES BILL_HDR(BILL_ID),
                           PAID_DT TEXT, PAID_AMT REAL, CHNL TEXT);
        CREATE TABLE LEAK_TKT (TKT_ID INTEGER PRIMARY KEY, ZN_CD TEXT REFERENCES DIST_ZONE(ZN_CD),
                               ACCT_NO TEXT, RPT_DT TEXT, SEV INTEGER, RSLV_DT TEXT, EST_LOSS_KL REAL);
    """)

    zones = [("N1", "Northgate"), ("N2", "Harbor Hill"), ("C1", "Old Town"), ("C2", "Market Flats"),
             ("E1", "Eastmere"), ("S1", "Southbank"), ("S2", "Quarry Rise"), ("W1", "Westfold")]
    for cd, nm in zones:
        conn.execute("INSERT INTO DIST_ZONE VALUES (?,?,?,?)",
                     (cd, nm, round(rng.uniform(280, 620), 1), rng.randint(4, 140)))

    rid = 0
    for typ, tiers in [("RES", [(0, 15, 1.10), (15, 40, 1.65), (40, None, 2.40)]),
                       ("COM", [(0, 100, 1.45), (100, None, 1.95)]),
                       ("IND", [(0, 500, 1.20), (500, None, 1.05)])]:
        for yr in (2024, 2025):
            for t, (lo, hi, r) in enumerate(tiers, 1):
                rid += 1
                conn.execute("INSERT INTO RATE_SCHED VALUES (?,?,?,?,?,?,?)",
                             (rid, typ, t, lo, hi, round(r * (1.06 if yr == 2025 else 1.0), 3), yr))

    accts = []
    for i in range(1, 1201):
        acct = f"W{i:05d}"
        typ = rng.choices(["RES", "COM", "IND"], [80, 16, 4])[0]
        zn = rng.choice(zones)[0]
        opened = date(2015, 1, 1) + timedelta(days=rng.randint(0, 3400))
        stat = rng.choices(["A", "C", "S"], [86, 10, 4])[0]
        closed = _d(opened + timedelta(days=rng.randint(200, 1500))) if stat == "C" else None
        name = (f"{rng.choice(FIRST)} {rng.choice(LAST)}" if typ == "RES"
                else f"{rng.choice(LAST)} {rng.choice(['Foods', 'Logistics', 'Textiles', 'Clinic', 'Bakery', 'Metals', 'Hotel'])}")
        senior = (rng.choice(["Y", "N", "N", "N"]) if typ == "RES" else "N")
        conn.execute("INSERT INTO ACCT_MSTR VALUES (?,?,?,?,?,?,?,?)",
                     (acct, name, typ, zn, _d(opened), closed, stat, senior))
        accts.append((acct, typ, zn, stat))

    mtr_id = rd_id = bill_id = pay_id = 0
    for acct, typ, zn, stat in accts:
        n_mtr = 2 if rng.random() < 0.08 else 1  # meter replacements
        base = {"RES": 12, "COM": 70, "IND": 420}[typ] * rng.uniform(0.5, 1.6)
        for m in range(n_mtr):
            mtr_id += 1
            conn.execute("INSERT INTO MTR VALUES (?,?,?,?,?)",
                         (mtr_id, acct, _d(date(2016, 1, 1) + timedelta(days=rng.randint(0, 3000))),
                          rng.choice([15, 20, 25, 40, 50]) if typ != "IND" else rng.choice([50, 80, 100]),
                          rng.choice(["Aquanta", "HydroSense", "Meterix"])))
            if m == n_mtr - 1 and stat != "C":
                cum = round(rng.uniform(100, 5000), 1)
                for k in range(12):  # monthly readings in 2025
                    rd_id += 1
                    usage = max(0.0, rng.gauss(base, base * 0.25))
                    cum = round(cum + usage, 1)
                    missing = rng.random() < 0.03
                    conn.execute("INSERT INTO MTR_RD VALUES (?,?,?,?,?)",
                                 (rd_id, mtr_id, _d(date(2025, k + 1, rng.randint(1, 5))),
                                  0.0 if missing else cum, 1 if rng.random() < 0.07 else 0))
        if stat == "C":
            continue
        for k in range(12):
            bill_id += 1
            usage = round(max(0.0, rng.gauss(base, base * 0.25)), 2)
            amt = round(usage * {"RES": 1.6, "COM": 1.7, "IND": 1.15}[typ] + 8.5, 2)
            due = date(2025, k + 1, 1) + timedelta(days=45)
            conn.execute("INSERT INTO BILL_HDR VALUES (?,?,?,?,?,?)",
                         (bill_id, acct, f"2025{k + 1:02d}", usage, amt, _d(due)))
            r = rng.random()
            if r < 0.90:
                pay_id += 1
                late = rng.random() < 0.12
                paid = due + timedelta(days=rng.randint(1, 40) if late else -rng.randint(0, 30))
                conn.execute("INSERT INTO PYMT VALUES (?,?,?,?,?)",
                             (pay_id, bill_id, _d(paid), amt if rng.random() < 0.93 else round(amt * 0.5, 2),
                              rng.choices(["ONL", "DD", "CSH", "CHQ"], [45, 35, 12, 8])[0]))

    for t in range(1, 421):
        zn = rng.choices([z[0] for z in zones], [8, 6, 14, 9, 7, 10, 12, 5])[0]
        rpt = date(2024, 1, 1) + timedelta(days=rng.randint(0, 720))
        sev = rng.choices([1, 2, 3], [55, 32, 13])[0]
        rslv = _d(rpt + timedelta(days=rng.randint(0, 25))) if rng.random() < 0.88 else None
        acct = rng.choice(accts)[0] if rng.random() < 0.4 else None
        conn.execute("INSERT INTO LEAK_TKT VALUES (?,?,?,?,?,?,?)",
                     (t, zn, acct, _d(rpt), sev, rslv, round(rng.uniform(0.5, 60) * sev, 1)))
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# vet_clinic
# ---------------------------------------------------------------------------

def build_vet_clinic(rng: random.Random) -> None:
    conn = _fresh("vet_clinic")
    conn.executescript("""
        CREATE TABLE CLINIC_SITE (SITE_ID INTEGER PRIMARY KEY, SITE_NM TEXT, CITY TEXT, OPEN_YR INTEGER);
        CREATE TABLE STAFF (STF_ID INTEGER PRIMARY KEY, SITE_ID INTEGER REFERENCES CLINIC_SITE(SITE_ID),
                            F_NM TEXT, L_NM TEXT, ROLE_CD TEXT, HIRE_DT TEXT);
        CREATE TABLE OWNER (OWN_ID INTEGER PRIMARY KEY, OWN_NM TEXT, PHN TEXT, CITY TEXT, REG_DT TEXT);
        CREATE TABLE PATIENT (PT_ID INTEGER PRIMARY KEY, OWN_ID INTEGER REFERENCES OWNER(OWN_ID), PT_NM TEXT,
                              SPC TEXT, BRD TEXT, DOB TEXT, SEX_CD TEXT, WT_KG REAL);
        CREATE TABLE VISIT (VST_ID INTEGER PRIMARY KEY, PT_ID INTEGER REFERENCES PATIENT(PT_ID),
                            SITE_ID INTEGER REFERENCES CLINIC_SITE(SITE_ID), STF_ID INTEGER REFERENCES STAFF(STF_ID),
                            VST_DT TEXT, VST_TYP TEXT, "Wait (min)" INTEGER);
        CREATE TABLE PROC_CAT (PROC_CD TEXT PRIMARY KEY, PROC_DESC TEXT, BASE_FEE REAL, CAT TEXT);
        CREATE TABLE VISIT_PROC (VST_ID INTEGER REFERENCES VISIT(VST_ID), PROC_CD TEXT REFERENCES PROC_CAT(PROC_CD),
                                 QTY INTEGER, FEE_CHG REAL);
        CREATE TABLE INV (INV_ID INTEGER PRIMARY KEY, VST_ID INTEGER REFERENCES VISIT(VST_ID), INV_DT TEXT,
                          TOT_AMT REAL, DISC_PCT REAL, PAID INTEGER);
        CREATE TABLE RX (RX_ID INTEGER PRIMARY KEY, VST_ID INTEGER REFERENCES VISIT(VST_ID), DRUG_NM TEXT,
                         DOSE_MG REAL, DAYS INTEGER);
    """)

    sites = [(1, "Riverside Animal Care", "Lowmoor", 2009), (2, "Pinecrest Vet", "Ashby", 2014),
             (3, "Harborview Pet Clinic", "Lowmoor", 2018), (4, "Meadowlark Veterinary", "Kelton", 2021)]
    conn.executemany("INSERT INTO CLINIC_SITE VALUES (?,?,?,?)", sites)

    staff, vets = [], []
    for s in range(1, 41):
        site = rng.randint(1, 4)
        role = rng.choices(["DVM", "VT", "REC"], [35, 40, 25])[0]
        conn.execute("INSERT INTO STAFF VALUES (?,?,?,?,?,?)",
                     (s, site, rng.choice(FIRST), rng.choice(LAST), role,
                      _d(date(2009, 1, 1) + timedelta(days=rng.randint(0, 5800)))))
        staff.append((s, site, role))
        if role == "DVM":
            vets.append((s, site))

    for o in range(1, 901):
        conn.execute("INSERT INTO OWNER VALUES (?,?,?,?,?)",
                     (o, f"{rng.choice(FIRST)} {rng.choice(LAST)}",
                      None if rng.random() < 0.06 else f"555-{rng.randint(1000, 9999)}",
                      rng.choice(["Lowmoor", "Ashby", "Kelton", "Dunmore", "Ashby"]),
                      _d(date(2012, 1, 1) + timedelta(days=rng.randint(0, 4700)))))

    breeds = {"CAN": ["Labrador", "Beagle", "Collie", "Mixed", "Poodle", "Greyhound"],
              "FEL": ["Siamese", "Maine Coon", "Mixed", "Persian"],
              "LAG": ["Lop", "Rex", "Mixed"], "AVI": ["Budgerigar", "Cockatiel", "Parrot"]}
    wt = {"CAN": (4, 45), "FEL": (2.5, 8), "LAG": (1, 4), "AVI": (0.03, 0.9)}
    pets = []
    for p in range(1, 1301):
        spc = rng.choices(list(breeds), [55, 35, 6, 4])[0]
        w = 0.0 if rng.random() < 0.05 else round(rng.uniform(*wt[spc]), 2)  # 0 = not recorded
        conn.execute("INSERT INTO PATIENT VALUES (?,?,?,?,?,?,?,?)",
                     (p, rng.randint(1, 900), rng.choice(["Milo", "Luna", "Bella", "Max", "Coco", "Pip", "Nala",
                                                          "Rocky", "Kiwi", "Olive", "Biscuit", "Juno"]),
                      spc, rng.choice(breeds[spc]),
                      _d(date(2008, 1, 1) + timedelta(days=rng.randint(0, 6000))),
                      rng.choice(["M", "F", "MN", "FS"]), w))
        pets.append(p)

    procs = [("EXM01", "Wellness exam", 55.0, "DX"), ("EXM02", "Sick exam", 70.0, "DX"),
             ("EMG01", "Emergency exam", 140.0, "DX"), ("LAB10", "Blood panel", 95.0, "DX"),
             ("LAB20", "Urinalysis", 45.0, "DX"), ("IMG01", "Radiograph", 120.0, "DX"),
             ("VAX01", "Rabies vaccine", 30.0, "VAX"), ("VAX02", "Combination vaccine", 38.0, "VAX"),
             ("TX010", "Fluid therapy", 85.0, "TX"), ("TX020", "Wound care", 60.0, "TX"),
             ("TX030", "Dental cleaning", 210.0, "TX"), ("SRG01", "Spay/neuter", 320.0, "SURG"),
             ("SRG02", "Mass removal", 540.0, "SURG"), ("SRG03", "Fracture repair", 1250.0, "SURG")]
    conn.executemany("INSERT INTO PROC_CAT VALUES (?,?,?,?)", procs)

    inv_id = rx_id = 0
    for v in range(1, 6001):
        vet, site = rng.choice(vets)
        typ = rng.choices(["WEL", "SICK", "EMG", "FUP"], [40, 35, 10, 15])[0]
        vdt = date(2024, 1, 1) + timedelta(days=rng.randint(0, 720))
        wait = None if rng.random() < 0.04 else (rng.randint(20, 180) if typ == "EMG" else rng.randint(0, 45))
        conn.execute("INSERT INTO VISIT VALUES (?,?,?,?,?,?,?)",
                     (v, rng.choice(pets), site, vet, _d(vdt), typ, wait))
        menu = {"WEL": ["EXM01", "VAX01", "VAX02", "LAB10"], "SICK": ["EXM02", "LAB10", "LAB20", "IMG01", "TX020"],
                "EMG": ["EMG01", "IMG01", "TX010", "SRG02", "SRG03"], "FUP": ["EXM02", "TX020", "LAB20"]}[typ]
        chosen = [menu[0]] + rng.sample(menu[1:], rng.randint(0, min(2, len(menu) - 1)))
        if typ == "WEL" and rng.random() < 0.05:
            chosen.append("SRG01")
        if rng.random() < 0.04:
            chosen.append("TX030")
        total = 0.0
        fees = {c: f for c, _, f, _ in procs}
        for c in chosen:
            qty = 2 if c in ("TX010", "LAB20") and rng.random() < 0.2 else 1
            charged = round(fees[c] * qty * rng.choice([1.0, 1.0, 1.0, 0.9, 1.1]), 2)
            total += charged
            conn.execute("INSERT INTO VISIT_PROC VALUES (?,?,?,?)", (v, c, qty, charged))
        if rng.random() < 0.97:  # a few visits never invoiced
            inv_id += 1
            disc = rng.choice([0.0, 0.0, 0.0, 5.0, 10.0])
            conn.execute("INSERT INTO INV VALUES (?,?,?,?,?,?)",
                         (inv_id, v, _d(vdt + timedelta(days=rng.randint(0, 3))),
                          round(total * (1 - disc / 100), 2), disc, 1 if rng.random() < 0.9 else 0))
        if typ in ("SICK", "EMG", "FUP") and rng.random() < 0.5:
            rx_id += 1
            drug, dose = rng.choice([("Amoxicillin", 250.0), ("Meloxicam", 1.5), ("Gabapentin", 100.0),
                                     ("Prednisolone", 5.0), ("Metronidazole", 250.0)])
            conn.execute("INSERT INTO RX VALUES (?,?,?,?,?)", (rx_id, v, drug, dose, rng.choice([5, 7, 10, 14])))
    conn.commit()
    conn.close()


def main() -> None:
    rng = random.Random(SEED)
    build_water_utility(rng)
    build_vet_clinic(rng)
    for db in ("water_utility", "vet_clinic"):
        conn = sqlite3.connect(DB_DIR / db / f"{db}.sqlite")
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        sizes = {t: conn.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in tables}
        conn.close()
        print(db, sizes)


if __name__ == "__main__":
    main()
