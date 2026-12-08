import sqlite3
from config.settings import DB_PATH


def get_connection() -> sqlite3.Connection:
    """Open a connection to the SQLite database.
    Rows behave like dictionaries: row["order_id"].
    """
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    name           TEXT    NOT NULL,
    email          TEXT    NOT NULL UNIQUE,
    phone          TEXT,
    password_hash  TEXT    NOT NULL,
    role           TEXT    NOT NULL CHECK (role IN ('customer', 'admin')),
    created_at     TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS orders (
    order_id         TEXT    PRIMARY KEY,          -- e.g. ORD1001
    user_id          INTEGER NOT NULL REFERENCES users(user_id),
    product_name     TEXT    NOT NULL,
    category         TEXT    NOT NULL,
    price            REAL    NOT NULL,
    order_date       TEXT    NOT NULL,             -- YYYY-MM-DD
    delivery_date    TEXT,                         -- NULL if not delivered yet
    status           TEXT    NOT NULL CHECK (status IN
                        ('Processing', 'Shipped', 'Out for Delivery', 'Delivered', 'Cancelled')),
    courier          TEXT,
    tracking_number  TEXT,
    is_returnable    INTEGER NOT NULL DEFAULT 1    -- 1 = yes, 0 = no
);

CREATE TABLE IF NOT EXISTS returns (
    return_id      TEXT    PRIMARY KEY,            -- e.g. RET-0001
    order_id       TEXT    NOT NULL REFERENCES orders(order_id),
    user_id        INTEGER NOT NULL REFERENCES users(user_id),
    reason         TEXT    NOT NULL,
    status         TEXT    NOT NULL DEFAULT 'Pending'
                       CHECK (status IN ('Pending', 'Approved', 'Rejected')),
    refund_amount  REAL    NOT NULL,
    admin_note     TEXT,
    reviewed_by    INTEGER REFERENCES users(user_id),
    created_at     TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at     TEXT
);

CREATE TABLE IF NOT EXISTS tool_logs (
    log_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER REFERENCES users(user_id),
    tool_name   TEXT    NOT NULL,
    tool_input  TEXT,
    tool_output TEXT,
    success     INTEGER NOT NULL DEFAULT 1,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
);
"""

def init_db() -> None:
    """Create all the tables if not exists yet."""
    with get_connection() as conn:
        conn.executescript(SCHEMA)

if __name__ == "__main__":
    init_db()
    print(f"Database ready at: {DB_PATH}")