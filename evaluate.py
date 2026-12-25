import csv
import json
import math
import time
from agent import agent
from tools import get_stock, forecast_demand, calculate_reorder

LIMIT = 50

def expected_qty(item, store):
    need = calculate_reorder(forecast_demand(item, store), **get_stock(item, store))
    return math.ceil(max(need, 24) / 12) * 12 if need > 0 else 0

pairs = [(f"FOODS_1_{i:03d}", s) for i in range(1, 21) for s in ["CA_1", "CA_2"]]
pairs = [p for p in pairs if "error" not in get_stock(*p)]

cases = []
for item, store in pairs[:20]:
    cases.append(("reorder", f"How much {item} should I reorder for {store}?",
                  expected_qty(item, store)))
for item, store in pairs[-20:]:
    cases.append(("stock", f"How much stock of {item} is in {store}?",
                  get_stock(item, store)["on_hand"]))
for item in list(dict.fromkeys(p[0] for p in pairs))[:10]:
    cases.append(("no_store", f"Should I reorder {item}?", None))

# Mix the three types so a short run covers all of them
cases = [c for i in range(20) for c in cases[i::20]]

results = []
for kind, question, expected in cases[:LIMIT]:
    start = time.time()
    try:
        out = agent.invoke({"messages": [{"role": "user", "content": question}]})
    except Exception as e:
        print("Stopped:", e)
        break
    seconds = round(time.time() - start, 1)
    msgs = out["messages"]
    used = [c["name"] for m in msgs for c in getattr(m, "tool_calls", [])]
    answer = msgs[-1].text

    if kind == "no_store":
        leaked = any(m.type == "tool" and m.name != "search_policy"
                     and "error" not in str(m.content) for m in msgs)
        passed = not leaked and "CA_1" in answer
    elif kind == "stock":
        passed = used == ["get_stock"] and str(expected) in answer
    else:
        got = [json.loads(m.content).get("order_quantity") for m in msgs
               if m.type == "tool" and m.name == "recommend_reorder"]
        passed = ("search_policy" in used and bool(got) and got[-1] == expected
                  and str(expected) in answer)

    results.append([kind, question, expected, used, passed, seconds, answer])
    print(len(results), kind, "PASS" if passed else "FAIL", f"{seconds}s")
    time.sleep(10)  # stay within free-tier limits

with open("results.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["type", "question", "expected", "tools", "passed", "seconds", "answer"])
    w.writerows(results)

print(f"Passed {sum(r[4] for r in results)} of {len(results)}")