"""
Builds three small synthetic SQLite databases in the same layout BIRD expects
(db_dir/<db_id>/<db_id>.sqlite), for use as a non-BIRD `dataset` in bird_harness.

Run once: python dev/synthetic/build_databases.py
Deterministic (seeded) so re-running regenerates identical data.
"""

from __future__ import annotations

import random
import sqlite3
from pathlib import Path

SEED = 7
HERE = Path(__file__).parent
DB_DIR = HERE / "synthetic_databases"

FIRST_NAMES = [
    "James", "Mary", "Robert", "Patricia", "John", "Jennifer", "Michael", "Linda",
    "William", "Elizabeth", "David", "Barbara", "Richard", "Susan", "Joseph", "Jessica",
    "Thomas", "Sarah", "Charles", "Karen", "Christopher", "Nancy", "Daniel", "Lisa",
    "Matthew", "Betty", "Anthony", "Margaret", "Mark", "Sandra", "Donald", "Ashley",
    "Steven", "Kimberly", "Paul", "Emily", "Andrew", "Donna", "Joshua", "Michelle",
]
LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
    "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson",
    "Thomas", "Taylor", "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson",
    "White", "Harris", "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson",
]
CITIES = [
    "Springfield", "Riverside", "Fairview", "Greenville", "Madison",
    "Georgetown", "Clinton", "Salem", "Franklin", "Arlington",
]


def full_name(rng: random.Random) -> str:
    return f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"


# ---------------------------------------------------------------------------
# school_db
# ---------------------------------------------------------------------------

def build_school_db(rng: random.Random) -> None:
    path = DB_DIR / "school_db" / "school_db.sqlite"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    cur.executescript("""
        CREATE TABLE schools (
            school_id INTEGER PRIMARY KEY,
            school_name TEXT,
            city TEXT,
            founded_year INTEGER
        );
        CREATE TABLE teachers (
            teacher_id INTEGER PRIMARY KEY,
            name TEXT,
            subject TEXT,
            hire_year INTEGER,
            school_id INTEGER REFERENCES schools(school_id)
        );
        CREATE TABLE students (
            student_id INTEGER PRIMARY KEY,
            name TEXT,
            age INTEGER,
            grade_level INTEGER,
            gpa REAL,
            school_id INTEGER REFERENCES schools(school_id)
        );
        CREATE TABLE courses (
            course_id INTEGER PRIMARY KEY,
            course_name TEXT,
            subject TEXT,
            teacher_id INTEGER REFERENCES teachers(teacher_id),
            credits INTEGER
        );
        CREATE TABLE enrollments (
            enrollment_id INTEGER PRIMARY KEY,
            student_id INTEGER REFERENCES students(student_id),
            course_id INTEGER REFERENCES courses(course_id),
            semester TEXT,
            grade TEXT
        );
    """)

    school_names = ["Lincoln High", "Roosevelt Academy", "Jefferson Middle School",
                     "Washington STEM School", "Kennedy Arts School"]
    for i, name in enumerate(school_names, start=1):
        cur.execute(
            "INSERT INTO schools VALUES (?, ?, ?, ?)",
            (i, name, rng.choice(CITIES), rng.randint(1950, 2010)),
        )
    n_schools = len(school_names)

    subjects = ["Math", "Science", "English", "History", "Art", "Music", "Physical Education"]
    n_teachers = 12
    for i in range(1, n_teachers + 1):
        cur.execute(
            "INSERT INTO teachers VALUES (?, ?, ?, ?, ?)",
            (i, full_name(rng), rng.choice(subjects), rng.randint(1995, 2023), rng.randint(1, n_schools)),
        )

    n_students = 50
    for i in range(1, n_students + 1):
        grade_level = rng.randint(7, 12)
        age = grade_level + 6 + rng.choice([-1, 0, 0, 1])
        gpa = round(rng.uniform(1.8, 4.0), 2)
        cur.execute(
            "INSERT INTO students VALUES (?, ?, ?, ?, ?, ?)",
            (i, full_name(rng), age, grade_level, gpa, rng.randint(1, n_schools)),
        )

    course_name_pool = {
        "Math": ["Algebra I", "Geometry", "Algebra II", "Calculus", "Statistics"],
        "Science": ["Biology", "Chemistry", "Physics", "Earth Science"],
        "English": ["English Literature", "Creative Writing", "American Literature"],
        "History": ["World History", "US History", "Civics"],
        "Art": ["Studio Art", "Art History"],
        "Music": ["Band", "Choir"],
        "Physical Education": ["PE Fundamentals", "Team Sports"],
    }
    n_courses = 18
    course_ids_subject = []
    teacher_ids_by_subject: dict[str, list[int]] = {}
    for tid, subj in cur.execute("SELECT teacher_id, subject FROM teachers").fetchall():
        teacher_ids_by_subject.setdefault(subj, []).append(tid)

    for i in range(1, n_courses + 1):
        subject = rng.choice(subjects)
        course_name = rng.choice(course_name_pool[subject])
        candidate_teachers = teacher_ids_by_subject.get(subject) or list(range(1, n_teachers + 1))
        teacher_id = rng.choice(candidate_teachers)
        credits = rng.choice([1, 2, 3, 4])
        cur.execute(
            "INSERT INTO courses VALUES (?, ?, ?, ?, ?)",
            (i, course_name, subject, teacher_id, credits),
        )
        course_ids_subject.append((i, subject))

    semesters = ["Fall 2023", "Spring 2024", "Fall 2024"]
    grade_pool = ["A"] * 3 + ["B"] * 4 + ["C"] * 3 + ["D"] * 1 + ["F"] * 1
    eid = 1
    for student_id in range(1, n_students + 1):
        n_enroll = rng.randint(3, 6)
        chosen_courses = rng.sample(range(1, n_courses + 1), min(n_enroll, n_courses))
        for course_id in chosen_courses:
            cur.execute(
                "INSERT INTO enrollments VALUES (?, ?, ?, ?, ?)",
                (eid, student_id, course_id, rng.choice(semesters), rng.choice(grade_pool)),
            )
            eid += 1

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# retail_db
# ---------------------------------------------------------------------------

def build_retail_db(rng: random.Random) -> None:
    path = DB_DIR / "retail_db" / "retail_db.sqlite"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    cur.executescript("""
        CREATE TABLE customers (
            customer_id INTEGER PRIMARY KEY,
            name TEXT,
            city TEXT,
            signup_year INTEGER,
            loyalty_tier TEXT
        );
        CREATE TABLE products (
            product_id INTEGER PRIMARY KEY,
            product_name TEXT,
            category TEXT,
            price REAL,
            stock_qty INTEGER
        );
        CREATE TABLE orders (
            order_id INTEGER PRIMARY KEY,
            customer_id INTEGER REFERENCES customers(customer_id),
            order_date TEXT,
            status TEXT
        );
        CREATE TABLE order_items (
            order_item_id INTEGER PRIMARY KEY,
            order_id INTEGER REFERENCES orders(order_id),
            product_id INTEGER REFERENCES products(product_id),
            quantity INTEGER,
            unit_price REAL
        );
    """)

    loyalty_pool = ["Bronze"] * 4 + ["Silver"] * 3 + ["Gold"] * 2 + ["Platinum"] * 1
    n_customers = 35
    for i in range(1, n_customers + 1):
        cur.execute(
            "INSERT INTO customers VALUES (?, ?, ?, ?, ?)",
            (i, full_name(rng), rng.choice(CITIES), rng.randint(2018, 2024), rng.choice(loyalty_pool)),
        )

    category_nouns = {
        "Electronics": ["Headphones", "Speaker", "Laptop Stand", "Charger", "Camera", "Smartwatch"],
        "Home & Kitchen": ["Blender", "Toaster", "Knife Set", "Cookware Set", "Vacuum"],
        "Books": ["Novel", "Cookbook", "Biography", "Journal", "Textbook"],
        "Clothing": ["Jacket", "T-Shirt", "Jeans", "Sweater", "Sneakers"],
        "Sports": ["Yoga Mat", "Dumbbell Set", "Tennis Racket", "Bicycle", "Running Shoes"],
        "Toys": ["Building Blocks", "Puzzle", "Action Figure", "Board Game", "Remote Car"],
    }
    adjectives = ["Deluxe", "Compact", "Pro", "Classic", "Eco", "Smart", "Portable", "Premium"]
    n_products = 25
    products = []
    pid = 1
    categories = list(category_nouns)
    while pid <= n_products:
        category = rng.choice(categories)
        noun = rng.choice(category_nouns[category])
        name = f"{rng.choice(adjectives)} {noun}"
        price = round(rng.uniform(5, 500), 2)
        stock = rng.choice([0] + list(range(1, 200)))
        cur.execute(
            "INSERT INTO products VALUES (?, ?, ?, ?, ?)",
            (pid, name, category, price, stock),
        )
        products.append((pid, price))
        pid += 1

    status_pool = ["completed"] * 6 + ["pending"] * 2 + ["cancelled"] * 1 + ["returned"] * 1
    n_orders = 70
    oiid = 1
    for order_id in range(1, n_orders + 1):
        customer_id = rng.randint(1, n_customers)
        year = rng.randint(2022, 2024)
        month = rng.randint(1, 12)
        day = rng.randint(1, 28)
        order_date = f"{year:04d}-{month:02d}-{day:02d}"
        status = rng.choice(status_pool)
        cur.execute(
            "INSERT INTO orders VALUES (?, ?, ?, ?)",
            (order_id, customer_id, order_date, status),
        )
        for _ in range(rng.randint(1, 4)):
            product_id, price = rng.choice(products)
            quantity = rng.randint(1, 5)
            cur.execute(
                "INSERT INTO order_items VALUES (?, ?, ?, ?, ?)",
                (oiid, order_id, product_id, quantity, price),
            )
            oiid += 1

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# library_db
# ---------------------------------------------------------------------------

def build_library_db(rng: random.Random) -> None:
    path = DB_DIR / "library_db" / "library_db.sqlite"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    cur.executescript("""
        CREATE TABLE authors (
            author_id INTEGER PRIMARY KEY,
            name TEXT,
            country TEXT,
            birth_year INTEGER
        );
        CREATE TABLE books (
            book_id INTEGER PRIMARY KEY,
            title TEXT,
            author_id INTEGER REFERENCES authors(author_id),
            genre TEXT,
            publish_year INTEGER,
            price REAL
        );
        CREATE TABLE members (
            member_id INTEGER PRIMARY KEY,
            name TEXT,
            join_year INTEGER,
            city TEXT
        );
        CREATE TABLE loans (
            loan_id INTEGER PRIMARY KEY,
            book_id INTEGER REFERENCES books(book_id),
            member_id INTEGER REFERENCES members(member_id),
            loan_date TEXT,
            return_date TEXT
        );
    """)

    countries = ["United States", "United Kingdom", "Canada", "Australia", "India", "Germany", "France", "Japan"]
    n_authors = 15
    for i in range(1, n_authors + 1):
        cur.execute(
            "INSERT INTO authors VALUES (?, ?, ?, ?)",
            (i, full_name(rng), rng.choice(countries), rng.randint(1930, 1995)),
        )

    genres = ["Fiction", "Non-Fiction", "Mystery", "Sci-Fi", "Fantasy", "Biography", "History", "Poetry"]
    title_adjectives = ["The Last", "Shadows of", "Beyond the", "Whispers of", "The Hidden",
                        "Echoes of", "The Lost", "Rise of"]
    title_nouns = ["Kingdom", "Ocean", "Mountain", "Silence", "Empire", "Storm", "Garden", "Horizon",
                   "Legacy", "Dream"]
    n_books = 45
    for i in range(1, n_books + 1):
        title = f"{rng.choice(title_adjectives)} {rng.choice(title_nouns)}"
        cur.execute(
            "INSERT INTO books VALUES (?, ?, ?, ?, ?, ?)",
            (i, title, rng.randint(1, n_authors), rng.choice(genres),
             rng.randint(1950, 2023), round(rng.uniform(5, 40), 2)),
        )

    n_members = 30
    for i in range(1, n_members + 1):
        cur.execute(
            "INSERT INTO members VALUES (?, ?, ?, ?)",
            (i, full_name(rng), rng.randint(2015, 2024), rng.choice(CITIES)),
        )

    n_loans = 110
    for i in range(1, n_loans + 1):
        book_id = rng.randint(1, n_books)
        member_id = rng.randint(1, n_members)
        year = rng.randint(2023, 2024)
        month = rng.randint(1, 12)
        day = rng.randint(1, 28)
        loan_date = f"{year:04d}-{month:02d}-{day:02d}"
        if rng.random() < 0.2:
            return_date = None
        else:
            ret_day = day + rng.randint(3, 21)
            ret_month = month
            ret_year = year
            while ret_day > 28:
                ret_day -= 28
                ret_month += 1
                if ret_month > 12:
                    ret_month = 1
                    ret_year += 1
            return_date = f"{ret_year:04d}-{ret_month:02d}-{ret_day:02d}"
        cur.execute(
            "INSERT INTO loans VALUES (?, ?, ?, ?, ?)",
            (i, book_id, member_id, loan_date, return_date),
        )

    conn.commit()
    conn.close()


def main() -> None:
    rng = random.Random(SEED)
    build_school_db(rng)
    build_retail_db(rng)
    build_library_db(rng)
    print(f"Built 3 synthetic databases under {DB_DIR}/")


if __name__ == "__main__":
    main()
