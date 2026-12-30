import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(42)

DATA_DIR = Path(__file__).parent

stores = [
    ("S001", "Indiranagar", "Bengaluru"),
    ("S002", "HSR Layout", "Bengaluru"),
    ("S003", "Anna Nagar", "Chennai"),
    ("S004", "Velachery", "Chennai"),
]

products = [
    ("P001", "Milk", "Dairy", 25, 20),
    ("P002", "Curd", "Dairy", 40, 30),
    ("P003", "Paneer", "Dairy", 95, 75),
    ("P004", "Apple", "Fruits", 120, 90),
    ("P005", "Banana", "Fruits", 45, 30),
    ("P006", "Tomato", "Vegetables", 35, 22),
    ("P007", "Potato", "Vegetables", 40, 28),
    ("P008", "Rice", "Grocery", 120, 95),
    ("P009", "Cooking Oil", "Grocery", 165, 140),
    ("P010", "Biscuits", "FMCG", 30, 22),
    ("P011", "Soap", "FMCG", 55, 40),
    ("P012", "Cereal", "Grocery", 220, 175),
]

start_date = date(2026, 11, 1)

transactions = []
inventory = []
traffic = []

order_number = 0
line_number = 0

def write_csv(filename, headers, rows):
    path = DATA_DIR / filename

    with open(path, "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(headers)
        writer.writerows(rows)

    print(f"{filename}: {len(rows):,} records")


for day in range(56):

    current_date = start_date + timedelta(days=day)

    for store_id, store_name, city in stores:

        available_products = []

        for product in products:

            product_id, name, category, price, cost = product

            availability_probability = 0.97

            # Simulate inventory availability problem
            if day >= 28 and store_id == "S002" and category == "Dairy":
                availability_probability = 0.55

            in_stock = int(
                random.random() < availability_probability
            )

            inventory.append([
                current_date,
                store_id,
                product_id,
                in_stock
            ])

            if in_stock:
                available_products.append(product)

        visitors = random.randint(120, 180)

        # Weekend effect
        if current_date.weekday() >= 5:
            visitors = int(visitors * 1.25)

        # Simulate declining footfall
        if day >= 28 and store_id == "S003":
            visitors = int(visitors * 0.75)

        orders = int(visitors * random.uniform(0.55, 0.70))

        traffic.append([
            current_date,
            store_id,
            visitors,
            orders
        ])

        for _ in range(orders):

            order_number += 1

            order_id = f"ORD{order_number:07d}"

            customer_id = f"C{random.randint(1, 5000):05d}"

            basket_size = random.randint(
                1, min(5, len(available_products))
            )

            basket = random.sample(
                available_products,
                basket_size
            )

            for product in basket:

                product_id, name, category, price, cost = product

                line_number += 1

                quantity = random.randint(1, 3)

                discount = random.choice(
                    [0, 0, 0, 0.05, 0.10]
                )

                selling_price = round(price * (1 - discount), 2)

                revenue = round(quantity * selling_price, 2)

                transactions.append([
                    f"L{line_number:08d}",
                    order_id,
                    current_date,
                    customer_id,
                    store_id,
                    product_id,
                    category,
                    quantity,
                    selling_price,
                    cost,
                    revenue
                ])


# Introduce an exact duplicate record
transactions.append(transactions[100].copy())

# Introduce invalid quantity in a separate transaction line
invalid_row = transactions[200].copy()
invalid_row[0] = "INVALID001"
invalid_row[7] = -5
invalid_row[10] = round(-5 * invalid_row[8], 2)

transactions.append(invalid_row)


write_csv(
    "stores.csv",
    ["store_id", "store_name", "city"],
    stores
)

write_csv(
    "products.csv",
    ["product_id", "product_name", "category",
     "regular_price", "unit_cost"],
    products
)

write_csv(
    "transactions.csv",
    ["line_id", "order_id", "transaction_date",
     "customer_id", "store_id", "product_id",
     "category", "quantity", "selling_price",
     "unit_cost", "revenue"],
    transactions
)

write_csv(
    "inventory_daily.csv",
    ["date", "store_id", "product_id", "in_stock"],
    inventory
)

write_csv(
    "store_traffic.csv",
    ["date", "store_id", "visitors", "orders"],
    traffic
)

print("\nSynthetic retail data generated successfully!")
print(f"Unique generated orders: {order_number:,}")
