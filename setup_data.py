import random
import duckdb

random.seed(42)

rows = []
for store_id in ["CA_1", "CA_2"]:
    for i in range(1, 21):
        item_id = f"FOODS_1_{i:03d}"
        on_hand = random.randint(0, 80)
        on_order = random.choice([0, 0, 20, 40])
        lead_time_days = random.randint(2, 7)
        rows.append((item_id, store_id, on_hand, on_order, lead_time_days))

con = duckdb.connect("stocksense.duckdb")
con.execute("""
    CREATE OR REPLACE TABLE stock (
        item_id VARCHAR,
        store_id VARCHAR,
        on_hand INTEGER,
        on_order INTEGER,
        lead_time_days INTEGER
    )
""")
con.executemany("INSERT INTO stock VALUES (?, ?, ?, ?, ?)", rows)
con.close()
print(f"Created stock table with {len(rows)} rows")
