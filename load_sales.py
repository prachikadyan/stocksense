import duckdb
import pandas as pd

sales = pd.read_csv("sales_train_evaluation.csv")
calendar = pd.read_csv("calendar.csv")

con = duckdb.connect("stocksense.duckdb")
items = con.execute("SELECT item_id, store_id FROM stock").df()
sales = sales.merge(items, on=["item_id", "store_id"])

day_cols = [c for c in sales.columns if c.startswith("d_")]
long = sales.melt(id_vars=["item_id", "store_id"], value_vars=day_cols,
                  var_name="d", value_name="units")
long = long.merge(calendar[["d", "date"]], on="d")
long["date"] = pd.to_datetime(long["date"])

con.execute("CREATE OR REPLACE TABLE sales AS "
            "SELECT item_id, store_id, date, units FROM long")
removed = con.execute(
    "DELETE FROM stock WHERE (item_id, store_id) NOT IN "
    "(SELECT item_id, store_id FROM sales) RETURNING item_id, store_id"
).fetchall()
print("Removed:", removed)
con.close()
print(f"Loaded {len(long)} rows")