import math
import chromadb
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.tools import ToolRuntime
from langchain_google_genai import ChatGoogleGenerativeAI

from tools import get_stock as read_stock, forecast_demand, calculate_reorder

load_dotenv()

with open("policies.md", encoding="utf-8") as f:
    sections = [s.strip() for s in f.read().split("## ") if s.strip()]

policies = chromadb.EphemeralClient().get_or_create_collection("policies")
policies.add(documents=sections, ids=[str(i) for i in range(len(sections))])

NO_STORE = {"error": "The user has not named this store. Ask: CA_1 or CA_2."}


def user_named(store_id: str, runtime: ToolRuntime) -> bool:
    """Check that the user actually typed this store ID."""
    return any(store_id.upper() in m.text.upper()
               for m in runtime.state["messages"] if m.type == "human")


def get_stock(item_id: str, store_id: str, runtime: ToolRuntime) -> dict:
    """Return current stock, stock on order and lead time."""
    if not user_named(store_id, runtime):
        return NO_STORE
    return read_stock(item_id, store_id)


def get_forecast(item_id: str, store_id: str, runtime: ToolRuntime,
                 days: int = 14) -> dict:
    """Forecast sales for an item in a store, with the total."""
    if not user_named(store_id, runtime):
        return NO_STORE
    daily = forecast_demand(item_id, store_id, days)
    return {"days": days, "daily": daily, "total": sum(daily)}


def search_policy(query: str) -> list[str]:
    """Search supplier and approval policies."""
    return policies.query(query_texts=[query], n_results=2)["documents"][0]


def recommend_reorder(item_id: str, store_id: str, pack_size: int,
                      min_order: int, runtime: ToolRuntime) -> dict:
    """Calculate the order quantity. Get pack_size and min_order from search_policy.
    days_covered is the lead time plus a 7-day review period."""
    if not user_named(store_id, runtime):
        return NO_STORE
    stock = read_stock(item_id, store_id)
    if "error" in stock:
        return stock
    forecast = forecast_demand(item_id, store_id)
    needed = calculate_reorder(forecast, **stock)
    final = 0
    if needed > 0:
        final = math.ceil(max(needed, min_order) / pack_size) * pack_size
    days = stock["lead_time_days"] + 7
    return {**stock, "days_covered": days,
            "forecast_demand": sum(forecast[:days]),
            "safety_stock": 10, "units_needed": needed,
            "order_quantity": final}


agent = create_agent(
    model=ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite"),
    tools=[get_stock, get_forecast, search_policy, recommend_reorder],
    system_prompt=(
        "You are an inventory planning assistant. Use the tools for all "
        "numbers and never guess them. Stock, forecast and reorder tools need "
        "an item ID and a store ID that the user has typed. There is no default "
        "store. If one is needed and missing, ask: CA_1 or CA_2. "
        "Before recommending an order, search the policies for pack size and "
        "for minimum order. Explain which rules changed the quantity and say "
        "that any order above zero needs manager approval. "
        "Never do arithmetic yourself. Quote only figures returned by tools."
    ),
)