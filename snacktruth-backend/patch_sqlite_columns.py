from app.extensions import db
from app import create_app

REQUIRED = {
    "foods": [
        ("upc", "TEXT"),
        ("category", "TEXT"),
        ("serving_size", "TEXT"),     # JSON -> TEXT in SQLite
        ("food_attributes", "TEXT"),  # JSON -> TEXT
        ("scores", "TEXT"),           # JSON -> TEXT
        ("search_text", "TEXT"),
    ],
    "brands": [("search_text", "TEXT")],
    "ingredients": [("search_text", "TEXT")],
    "harmful_ingredients": [
        ("specific_foods", "TEXT"),   # JSON -> TEXT
        ("brands", "TEXT"),           # JSON -> TEXT
    ],
}

def table_cols(conn, table):
    cur = conn.execute(f'PRAGMA table_info("{table}")')
    return {row[1] for row in cur.fetchall()}

def main():
    app = create_app()
    with app.app_context():
        eng = db.engine
        if eng.dialect.name != "sqlite":
            print("Not SQLite; nothing to patch.")
            return
        with eng.begin() as conn:
            for table, cols in REQUIRED.items():
                existing = table_cols(conn.connection, table)
                for name, sqltype in cols:
                    if name not in existing:
                        print(f'ALTER TABLE {table} ADD COLUMN {name} {sqltype} ;')
                        conn.exec_driver_sql(f'ALTER TABLE {table} ADD COLUMN "{name}" {sqltype}')
        print("Done.")
if __name__ == "__main__":
    main()
