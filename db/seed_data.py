"""
Seed SupportPilot with sample users, orders and returns.

- 12 hand-picked scenario orders (ORD1001-ORD1012) for demo/testing
- 88 generated orders (ORD1013-ORD1100) for realistic volume
- Dates are relative to today so return-window rules always work
- Fixed random seed -> same data on every run

Run:  python -m db.seed_data          (seeds only if empty)
      python -m db.seed_data --reset  (wipes and re-seeds)
"""

import random
import sys
from datetime import date, timedelta

import bcrypt

from db.database import get_connection, init_db

RANDOM_SEED = 42
TOTAL_ORDERS = 100


def hash_password(password: str) -> str:
    """Hash a password with bcrypt (never store plain text)."""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def days_ago(n: int) -> str:
    """Return the date n days before today as YYYY-MM-DD."""
    return (date.today() - timedelta(days=n)).isoformat()


# ================= USERS =================
STAFF = [
    # (name, email, phone, password, role)
    ("Support Admin", "admin@supportpilot.com", "9173079065", "capstoneadmin", "admin"),
    ("Meet Darji", "meet.darji@supportpilot.com", "9173079065", "capstoneadmin", "admin"),
]

# First 4 are the demo customers used in the scenario orders
CUSTOMER_NAMES = [
    "Priya Sharma",
    "Rahul Verma",
    "Ananya Iyer",
    "Arjun Mehta",
    "Sneha Reddy",
    "Vikram Singh",
    "Kavya Nair",
    "Rohan Gupta",
    "Isha Patel",
    "Aditya Joshi",
    "Meera Pillai",
    "Karan Malhotra",
    "Divya Menon",
    "Siddharth Rao",
    "Pooja Desai",
    "Amit Kulkarni",
    "Riya Chatterjee",
    "Nikhil Bansal",
    "Tanvi Shah",
    "Harsh Agarwal",
    "Shruti Mishra",
    "Varun Saxena",
    "Aisha Khan",
    "Manish Tiwari",
    "Lakshmi Krishnan",
]
CUSTOMER_PASSWORD = "capstonebatch2"


def email_for(name: str) -> str:
    """'Priya Sharma' -> 'priya.sharma@gmail.com'"""
    return name.lower().replace(" ", ".") + "@gmail.com"


# ================= SCENARIO ORDERS (fixed, for demo) =================
# (order_id, customer_name, product, category, price,
#  ordered_days_ago, delivered_days_ago or None, status, courier, tracking, is_returnable)
SCENARIO_ORDERS = [
    (
        "ORD1001",
        "Priya Sharma",
        "boAt Rockerz 450 Headphones",
        "Electronics",
        1499,
        6,
        3,
        "Delivered",
        "Delhivery",
        "DLV100100101",
        1,
    ),  # eligible return
    (
        "ORD1002",
        "Priya Sharma",
        "Cotton Kurta Set",
        "Fashion",
        1299,
        20,
        15,
        "Delivered",
        "Ekart",
        "EKT100200202",
        1,
    ),  # window expired
    (
        "ORD1003",
        "Priya Sharma",
        "Noise ColorFit Smartwatch",
        "Electronics",
        2999,
        2,
        None,
        "Shipped",
        "Blue Dart",
        "BLD100300303",
        1,
    ),  # in transit
    (
        "ORD1004",
        "Rahul Verma",
        "Samsung Galaxy M35 Smartphone",
        "Electronics",
        16999,
        5,
        2,
        "Delivered",
        "Blue Dart",
        "BLD100400404",
        1,
    ),  # eligible, high value
    (
        "ORD1005",
        "Rahul Verma",
        "Innerwear Pack of 3",
        "Fashion",
        599,
        3,
        1,
        "Delivered",
        "Delhivery",
        "DLV100500505",
        0,
    ),  # not returnable
    (
        "ORD1006",
        "Rahul Verma",
        "Prestige Pressure Cooker 5L",
        "Home & Kitchen",
        1899,
        0,
        None,
        "Processing",
        None,
        None,
        1,
    ),  # just placed
    (
        "ORD1007",
        "Ananya Iyer",
        "Puma Running Shoes",
        "Footwear",
        3499,
        7,
        4,
        "Delivered",
        "Xpressbees",
        "XPB100700707",
        1,
    ),  # pending return exists
    (
        "ORD1008",
        "Ananya Iyer",
        "Philips Hair Dryer",
        "Personal Care",
        1199,
        3,
        None,
        "Out for Delivery",
        "Ekart",
        "EKT100800808",
        1,
    ),
    (
        "ORD1009",
        "Ananya Iyer",
        "Atomic Habits (Paperback)",
        "Books",
        399,
        4,
        None,
        "Cancelled",
        None,
        None,
        1,
    ),  # cancelled
    (
        "ORD1010",
        "Arjun Mehta",
        "HP Wireless Mouse",
        "Electronics",
        799,
        12,
        10,
        "Delivered",
        "Delhivery",
        "DLV101001010",
        1,
    ),  # return approved
    (
        "ORD1011",
        "Arjun Mehta",
        "Wildcraft Backpack",
        "Bags",
        1599,
        9,
        6,
        "Delivered",
        "Xpressbees",
        "XPB101101111",
        1,
    ),  # return rejected
    (
        "ORD1012",
        "Arjun Mehta",
        "Milton Water Bottle 1L",
        "Home & Kitchen",
        499,
        10,
        7,
        "Delivered",
        "Ekart",
        "EKT101201212",
        1,
    ),  # last day of window
]

# (return_id, order_id, reason, status, refund_amount, admin_note, created_days_ago)
SCENARIO_RETURNS = [
    ("RET-0001", "ORD1007", "Size too small", "Pending", 3499, None, 1),
    (
        "RET-0002",
        "ORD1010",
        "Left click not working",
        "Approved",
        799,
        "Defect confirmed. Refund issued.",
        8,
    ),
    (
        "RET-0003",
        "ORD1011",
        "Changed my mind",
        "Rejected",
        1599,
        "Item shows signs of use.",
        4,
    ),
]

# ================= CATALOGUE for generated orders =================
# (product, category, price, is_returnable)
CATALOGUE = [
    ("Apple AirPods (2nd Gen)", "Electronics", 12900, 1),
    ("JBL Flip 6 Bluetooth Speaker", "Electronics", 9999, 1),
    ("Mi Power Bank 20000mAh", "Electronics", 2199, 1),
    ("Logitech MK270 Keyboard Combo", "Electronics", 1795, 1),
    ("Redmi Note 13 Smartphone", "Electronics", 17999, 1),
    ("SanDisk 128GB Pen Drive", "Electronics", 899, 1),
    ("Levi's Slim Fit Jeans", "Fashion", 2499, 1),
    ("Allen Solly Formal Shirt", "Fashion", 1599, 1),
    ("Biba Anarkali Kurta", "Fashion", 2199, 1),
    ("Socks Pack of 5", "Fashion", 399, 0),
    ("Nike Revolution 6 Shoes", "Footwear", 3695, 1),
    ("Bata Formal Leather Shoes", "Footwear", 2299, 1),
    ("Crocs Classic Clogs", "Footwear", 2995, 1),
    ("Pigeon Non-Stick Tawa", "Home & Kitchen", 749, 1),
    ("Borosil Glass Lunch Box Set", "Home & Kitchen", 1299, 1),
    ("Bajaj Mixer Grinder 750W", "Home & Kitchen", 3499, 1),
    ("Solimo Bedsheet Double", "Home & Kitchen", 899, 1),
    ("Mamaearth Face Wash", "Personal Care", 349, 0),
    ("Philips Trimmer BT3221", "Personal Care", 1649, 1),
    ("Lakme Lipstick Set", "Personal Care", 699, 0),
    ("The Psychology of Money", "Books", 299, 1),
    ("Rich Dad Poor Dad", "Books", 349, 1),
    ("Skybags Laptop Backpack", "Bags", 1899, 1),
    ("American Tourister Trolley Bag", "Bags", 5499, 1),
    ("Boldfit Yoga Mat", "Sports & Fitness", 799, 1),
    ("Cosco Football Size 5", "Sports & Fitness", 649, 1),
    ("Fastrack Analog Watch", "Accessories", 1995, 1),
    ("Ray-Ban Aviator Sunglasses", "Accessories", 7590, 1),
    ("Lego Classic Brick Box", "Toys", 2499, 1),
    ("Funskool Monopoly Board Game", "Toys", 999, 1),
]

COURIERS = {"Delhivery": "DLV", "Blue Dart": "BLD", "Ekart": "EKT", "Xpressbees": "XPB"}

RETURN_REASONS = [
    "Size does not fit",
    "Product damaged on arrival",
    "Received wrong item",
    "Quality not as expected",
    "Item stopped working",
    "Colour different from picture",
]
ADMIN_NOTES = {
    "Approved": "Verified. Refund issued to original payment method.",
    "Rejected": "Return conditions not met as per policy.",
}


def generate_orders(rng: random.Random, customer_names: list[str]) -> list[tuple]:
    """Create realistic random orders for non-demo customers."""
    orders = []
    for i in range(len(SCENARIO_ORDERS) + 1, TOTAL_ORDERS + 1):
        order_id = f"ORD{1000 + i}"
        customer = rng.choice(customer_names)
        product, category, price, returnable = rng.choice(CATALOGUE)
        ordered = rng.randint(0, 60)

        # Decide status from how long ago it was ordered
        if rng.random() < 0.08:
            status, delivered = "Cancelled", None
        elif ordered <= 1:
            status, delivered = "Processing", None
        elif ordered <= 3:
            status, delivered = "Shipped", None
        elif ordered == 4:
            status, delivered = "Out for Delivery", None
        else:
            status, delivered = "Delivered", ordered - rng.randint(2, 5)

        if status in ("Processing", "Cancelled"):
            courier, tracking = None, None
        else:
            courier = rng.choice(list(COURIERS))
            tracking = f"{COURIERS[courier]}{rng.randint(10**8, 10**9 - 1)}"

        orders.append(
            (
                order_id,
                customer,
                product,
                category,
                price,
                ordered,
                delivered,
                status,
                courier,
                tracking,
                returnable,
            )
        )
    return orders


def generate_returns(
    rng: random.Random, orders: list[tuple], count: int = 15
) -> list[tuple]:
    """Create returns for some delivered, returnable generated orders."""
    eligible = [o for o in orders if o[7] == "Delivered" and o[10] == 1]
    chosen = rng.sample(eligible, min(count, len(eligible)))
    returns = []
    next_id = len(SCENARIO_RETURNS) + 1
    for order in chosen:
        order_id, price, delivered = order[0], order[4], order[6]
        status = rng.choice(["Pending", "Approved", "Approved", "Rejected"])
        created = rng.randint(
            max(0, delivered - 7), delivered
        )  # within 7 days of delivery
        returns.append(
            (
                f"RET-{next_id:04d}",
                order_id,
                rng.choice(RETURN_REASONS),
                status,
                price,
                ADMIN_NOTES.get(status),
                created,
            )
        )
        next_id += 1
    return returns


def clear_data(conn) -> None:
    """Delete all rows (children first because of foreign keys)."""
    for table in ("tool_logs", "returns", "orders", "users"):
        conn.execute(f"DELETE FROM {table}")
    conn.execute("DELETE FROM sqlite_sequence")


def seed_database(reset: bool = False) -> bool:
    """Create tables and insert sample data. Returns True if data was inserted."""
    init_db()
    rng = random.Random(RANDOM_SEED)

    with get_connection() as conn:
        already_seeded = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] > 0
        if already_seeded and not reset:
            return False
        if reset:
            clear_data(conn)

        # ---- Users ----
        name_to_id = {}
        email_to_id = {}
        for name, email, phone, password, role in STAFF:
            cur = conn.execute(
                "INSERT INTO users (name, email, phone, password_hash, role) VALUES (?, ?, ?, ?, ?)",
                (name, email, phone, hash_password(password), role),
            )
            email_to_id[email] = cur.lastrowid

        customer_hash = hash_password(
            CUSTOMER_PASSWORD
        )  # same demo password for all customers
        for idx, name in enumerate(CUSTOMER_NAMES):
            phone = f"98765{43210 + idx}"
            cur = conn.execute(
                "INSERT INTO users (name, email, phone, password_hash, role) VALUES (?, ?, ?, ?, 'customer')",
                (name, email_for(name), phone, customer_hash),
            )
            name_to_id[name] = cur.lastrowid

        # ---- Orders ----
        other_customers = CUSTOMER_NAMES[4:]  # keep demo customers' orders predictable
        all_orders = SCENARIO_ORDERS + generate_orders(rng, other_customers)
        order_owner = {}
        for (
            order_id,
            customer,
            product,
            category,
            price,
            ordered,
            delivered,
            status,
            courier,
            tracking,
            returnable,
        ) in all_orders:
            conn.execute(
                "INSERT INTO orders (order_id, user_id, product_name, category, price, order_date,"
                " delivery_date, status, courier, tracking_number, is_returnable)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    order_id,
                    name_to_id[customer],
                    product,
                    category,
                    price,
                    days_ago(ordered),
                    days_ago(delivered) if delivered is not None else None,
                    status,
                    courier,
                    tracking,
                    returnable,
                ),
            )
            order_owner[order_id] = name_to_id[customer]

        # ---- Returns ----
        generated_orders = all_orders[len(SCENARIO_ORDERS) :]
        all_returns = SCENARIO_RETURNS + generate_returns(rng, generated_orders)
        admin_id = email_to_id["admin@supportpilot.com"]
        for return_id, order_id, reason, status, refund, note, created in all_returns:
            reviewed = admin_id if status != "Pending" else None
            conn.execute(
                "INSERT INTO returns (return_id, order_id, user_id, reason, status, refund_amount,"
                " admin_note, reviewed_by, created_at, updated_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    return_id,
                    order_id,
                    order_owner[order_id],
                    reason,
                    status,
                    refund,
                    note,
                    reviewed,
                    days_ago(created),
                    days_ago(created) if reviewed else None,
                ),
            )
    return True


if __name__ == "__main__":
    reset_flag = "--reset" in sys.argv
    inserted = seed_database(reset=reset_flag)
    print(
        "Sample data inserted."
        if inserted
        else "Data already exists. Use --reset to re-seed."
    )
