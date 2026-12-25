import math
import duckdb


def get_stock(item_id: str, store_id: str) -> dict:
    """Return current stock, stock on order and lead time for an item in a store."""
    con = duckdb.connect("stocksense.duckdb", read_only=True)
    row = con.execute(
        "SELECT on_hand, on_order, lead_time_days FROM stock "
        "WHERE item_id = ? AND store_id = ?",
        [item_id, store_id],
    ).fetchone()
    con.close()

    if row is None:
        return {"error": f"No stock record for {item_id} in {store_id}"}
    return {"on_hand": row[0], "on_order": row[1], "lead_time_days": row[2]}


def forecast_demand(item_id: str, store_id: str, days: int = 14) -> list[float]:
    """Forecast daily sales as the average of the same weekday over 4 weeks."""
    con = duckdb.connect("stocksense.duckdb", read_only=True)
    rows = con.execute(
        "SELECT units FROM sales WHERE item_id = ? AND store_id = ? "
        "ORDER BY date DESC LIMIT 28",
        [item_id, store_id],
    ).fetchall()
    con.close()

    if len(rows) < 28:
        raise ValueError(f"Not enough sales history for {item_id} in {store_id}")
    history = [r[0] for r in rows][::-1]
    return [sum(history[d % 7::7]) / 4 for d in range(days)]


def calculate_reorder(forecast: list[float], on_hand: int, on_order: int,
                      lead_time_days: int, safety_stock: int = 10,
                      review_days: int = 7) -> int:
    """Return how many units to order. forecast holds predicted daily sales."""
    days = lead_time_days + review_days
    if len(forecast) < days:
        raise ValueError(f"Need a forecast for at least {days} days")
    needed = sum(forecast[:days]) + safety_stock
    return max(0, math.ceil(needed - on_hand - on_order))


if __name__ == "__main__":
    stock = get_stock("FOODS_1_001", "CA_1")
    print(stock)
    forecast = forecast_demand("FOODS_1_001", "CA_1")
    print(forecast)
    print(calculate_reorder(forecast, **stock))