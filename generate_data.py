import sqlite3
import random
from datetime import date, timedelta

random.seed(42)

DB_PATH = "retail_analytics.db"

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

cur.executescript("""
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS customers;

CREATE TABLE customers (
    customer_id     INTEGER PRIMARY KEY,
    customer_name   TEXT NOT NULL,
    city            TEXT NOT NULL,
    region          TEXT NOT NULL,
    segment         TEXT NOT NULL,      -- Consumer, Corporate, Small Business
    signup_date     TEXT NOT NULL
);

CREATE TABLE products (
    product_id      INTEGER PRIMARY KEY,
    product_name    TEXT NOT NULL,
    category        TEXT NOT NULL,
    sub_category    TEXT NOT NULL,
    unit_price      REAL NOT NULL       -- INR
);

CREATE TABLE orders (
    order_id        INTEGER PRIMARY KEY,
    customer_id     INTEGER NOT NULL,
    order_date      TEXT NOT NULL,
    order_status    TEXT NOT NULL,      -- Delivered, Cancelled, Returned
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

CREATE TABLE order_items (
    order_item_id   INTEGER PRIMARY KEY,
    order_id        INTEGER NOT NULL,
    product_id      INTEGER NOT NULL,
    quantity        INTEGER NOT NULL,
    unit_price      REAL NOT NULL,
    discount_pct    REAL NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders(order_id),
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);
""")

# ---------- Customers ----------
cities_regions = [
    ("Mumbai", "West"), ("Pune", "West"), ("Ahmedabad", "West"),
    ("Bangalore", "South"), ("Chennai", "South"), ("Hyderabad", "South"),
    ("Delhi", "North"), ("Jaipur", "North"), ("Chandigarh", "North"),
    ("Kolkata", "East"), ("Patna", "East"), ("Bhubaneswar", "East"),
]
first_names = ["Aarav","Vivaan","Aditya","Vihaan","Arjun","Sai","Reyansh","Ayaan","Krishna","Ishaan",
               "Ananya","Diya","Saanvi","Aadhya","Kiara","Myra","Anika","Navya","Riya","Ira",
               "Rohan","Karan","Neha","Priya","Simran","Rahul","Sneha","Pooja","Amit","Varun"]
last_names = ["Sharma","Verma","Gupta","Reddy","Iyer","Nair","Patel","Mehta","Singh","Rao",
              "Kapoor","Malhotra","Chatterjee","Bose","Joshi","Desai","Kulkarni","Menon","Pillai","Agarwal"]
segments = ["Consumer", "Corporate", "Small Business"]
seg_weights = [0.6, 0.15, 0.25]

customers = []
start_signup = date(2023, 1, 1)
end_signup = date(2025, 10, 1)
for cid in range(1, 801):
    name = f"{random.choice(first_names)} {random.choice(last_names)}"
    city, region = random.choice(cities_regions)
    segment = random.choices(segments, weights=seg_weights)[0]
    days_range = (end_signup - start_signup).days
    signup = start_signup + timedelta(days=random.randint(0, days_range))
    customers.append((cid, name, city, region, segment, signup.isoformat()))

cur.executemany("INSERT INTO customers VALUES (?,?,?,?,?,?)", customers)

# ---------- Products ----------
catalog = {
    "Electronics": ["Wireless Earbuds", "Smartwatch", "Bluetooth Speaker", "Power Bank",
                     "Mobile Cover", "USB-C Cable", "Laptop Sleeve", "Fitness Band"],
    "Apparel": ["Cotton Kurta", "Denim Jacket", "Formal Shirt", "Ethnic Saree",
                "Sports Tee", "Casual Trousers", "Winter Hoodie", "Nightwear Set"],
    "Home & Kitchen": ["Non-stick Pan", "Steel Water Bottle", "LED Lamp", "Storage Organizer",
                       "Cushion Cover Set", "Ceramic Dinner Set", "Mixer Jar", "Wall Clock"],
    "Beauty & Personal Care": ["Face Serum", "Herbal Shampoo", "Lip Balm Set", "Sunscreen SPF50",
                               "Beard Trimmer", "Body Lotion", "Kajal Set", "Hair Oil"],
    "Grocery": ["Basmati Rice 5kg", "Cold Pressed Oil 1L", "Assorted Dry Fruits", "Masala Combo Pack",
                "Green Tea Box", "Organic Atta 5kg", "Ghee 1L", "Millet Combo"],
    "Sports & Fitness": ["Yoga Mat", "Resistance Bands", "Skipping Rope", "Cricket Kit",
                         "Badminton Racquet Set", "Dumbbell Pair 5kg", "Football", "Gym Gloves"],
}
products = []
pid = 1
for cat, items in catalog.items():
    for item in items:
        price = round(random.uniform(199, 4999), 2)
        products.append((pid, item, cat, cat.split(" &")[0], price))
        pid += 1

cur.executemany("INSERT INTO products VALUES (?,?,?,?,?)", products)

# ---------- Orders + Order Items ----------
start_order = date(2024, 1, 1)
end_order = date(2025, 12, 31)
total_days = (end_order - start_order).days

# Some customers are "loyal repeaters", some are "one-and-done" -> for cohort/retention realism
customer_ids = [c[0] for c in customers]
loyal = set(random.sample(customer_ids, int(len(customer_ids) * 0.35)))

order_id = 1
item_id = 1
orders_rows = []
items_rows = []

for cid, cname, city, region, segment, signup in customers:
    signup_d = date.fromisoformat(signup)
    order_start = max(signup_d, start_order)
    if order_start > end_order:
        continue
    n_orders = random.randint(3, 9) if cid in loyal else random.randint(1, 3)
    for _ in range(n_orders):
        days_since_start = (end_order - order_start).days
        if days_since_start <= 0:
            continue
        # Festive season boost: weight Oct-Nov more heavily
        for _try in range(3):
            offset = random.randint(0, days_since_start)
            odate = order_start + timedelta(days=offset)
            if odate.month in (10, 11) or random.random() < 0.4:
                break
        status = random.choices(
            ["Delivered", "Returned", "Cancelled"], weights=[0.85, 0.08, 0.07]
        )[0]
        orders_rows.append((order_id, cid, odate.isoformat(), status))

        n_items = random.randint(1, 4)
        chosen_products = random.sample(products, n_items)
        for prod in chosen_products:
            pid_, pname, pcat, psub, pprice = prod
            qty = random.randint(1, 3)
            discount = random.choice([0, 0, 0, 5, 10, 10, 15, 20]) / 100
            items_rows.append((item_id, order_id, pid_, qty, pprice, discount))
            item_id += 1
        order_id += 1

cur.executemany("INSERT INTO orders VALUES (?,?,?,?)", orders_rows)
cur.executemany("INSERT INTO order_items VALUES (?,?,?,?,?,?)", items_rows)

conn.commit()

print(f"Customers: {len(customers)}")
print(f"Products: {len(products)}")
print(f"Orders: {len(orders_rows)}")
print(f"Order items: {len(items_rows)}")

conn.close()
