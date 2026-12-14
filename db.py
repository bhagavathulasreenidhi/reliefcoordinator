"""Database connection and helper functions (MySQL)."""
import mysql.connector

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "sreenidhi@2410",   # change this
}
DB_NAME = "relief_db"


def get_connection(use_db=True):
    cfg = dict(DB_CONFIG)
    if use_db:
        cfg["database"] = DB_NAME
    return mysql.connector.connect(**cfg)


def run_sql_file(path):
    """Execute every statement in a .sql file."""
    conn = get_connection(use_db=False)
    cur = conn.cursor()
    with open(path, encoding="utf-8") as f:
        script = f.read()
    for stmt in script.split(";"):
        if stmt.strip():
            cur.execute(stmt)
    conn.commit()
    cur.close()
    conn.close()


def query(sql, params=None):
    """Run a SELECT and return a list of dict rows."""
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute(sql, params or ())
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows


def execute(sql, params=None):
    """Run an INSERT/UPDATE/DELETE and return the new row id."""
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(sql, params or ())
        conn.commit()
        return cur.lastrowid
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def lookup(table, id_col, name_col):
    """Return {'3 - Armoor Relief Centre': 3, ...} for dropdown menus.
    table/column names are fixed strings written by us, never user input."""
    rows = query(f"SELECT {id_col}, {name_col} FROM {table} ORDER BY {id_col}")
    return {f"{r[id_col]} - {r[name_col]}": r[id_col] for r in rows}


if __name__ == "__main__":
    run_sql_file("schema.sql")
    run_sql_file("sample_data.sql")
    print("Database created and sample data loaded.")
    print(query("SELECT * FROM available_stock"))
