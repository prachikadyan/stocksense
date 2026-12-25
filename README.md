# StockSense: Agentic Inventory Planning Assistant

An agent that answers stock and reorder questions, applies supplier policies
and waits for human approval before saving a draft order.

**Stack:** Gemini, LangChain agents, Chroma (RAG), DuckDB, Streamlit

## How it works
The LLM chooses which tool to call. Quantities are calculated in Python.
The forecast is a baseline: the same-weekday average over the last 4 weeks.

## Results
| Version | Passed | Notes |
|---|---|---|
| 1 | 48/50 | 45 unique questions. One store guess, one over-strict check |
| 2 | 50/50 | Store check added in code, test corrected |

The two versions use slightly different tests. The checks cover tool use and
numbers, not the quality of the explanations.

## Limitations
Sales data is from the Kaggle M5 competition. Stock levels, lead times and
supplier policies are made up. No orders are sent to suppliers.

## Run it
1. `pip install -r requirements.txt`
2. Add `GOOGLE_API_KEY=...` to a `.env` file
3. Put M5 `calendar.csv` and `sales_train_evaluation.csv` in the folder
4. `python setup_data.py`, then `python load_sales.py`
5. `streamlit run app.py`
