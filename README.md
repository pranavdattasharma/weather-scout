# Weather Scout (## Live demo

[Open Weather Scout](https://weather-scout-umsg9w3dthpdvyzaxurcdu.streamlit.app))

Weather Scout is a small Streamlit app for comparing live 7-day forecasts across up to five cities. It helps a traveler or event planner quickly compare daytime comfort and rain, then gives a suggested day and a copyable/downloadable summary.

## Requirements and API

- **Python + Streamlit app** with interactive city search, comparison, filters, forecast detail, and charts.
- **Live public data with no key:** Open-Meteo's Geocoding API resolves city names to coordinates; its Forecast API provides current conditions and daily highs, lows, rain probability, and precipitation. No signup or key is needed for this non-commercial demo. Review the current terms before commercial use.
- Docs: [Geocoding API](https://open-meteo.com/en/docs/geocoding-api) and [Forecast API](https://open-meteo.com/en/docs).
- API access can fail due to a local connection, upstream outage, invalid place, or a slow response. The app shows friendly errors and uses an 8-second request timeout. It does not pretend live weather data is available offline.

## Run locally

From the `weather-scout` folder:

```bash
# Windows PowerShell (no activation policy change needed)
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m streamlit run app.py
```

On macOS/Linux, create `.venv` with `python3 -m venv .venv`, activate it with `source .venv/bin/activate`, then run `python -m pip install -r requirements.txt` and `python -m streamlit run app.py`. Open the local URL printed by Streamlit (normally `http://localhost:8501`). A working internet connection is needed for live lookups. No environment variables or secrets are required.

## Use it

1. Search for a city, choose the intended match (city/region/country are shown), then add it. Add a country or region after a comma to narrow results, for example `Paris, France`.
2. Adjust the minimum average daytime high and maximum average rain probability. Up to five places can be compared.
3. Expand each city's forecast for daily details and temperature chart.
4. Copy the text brief from the page or download the TXT and CSV reports.

## Value added

Each destination gets a comfort score, average high, average rain chance, wet-day count, a lower-rain mild-day suggestion, and practical rain guidance. The score is an intentionally simple, transparent heuristic: it rewards highs near 22°C and discounts high daily rain probability. It is not a medical, safety, or official tourism rating; the underlying forecast can change.

## Edge cases handled

- Blank or one-character search and overlong query: rejected before a network lookup.
- No geocoding match: friendly spelling/alternate-name guidance. Multiple results show the city, administrative area, country, and location type so the user can choose the intended match.
- Duplicate city, and comparison cap of five: explained in the sidebar.
- Strict filter removes every city: guidance to widen the range.
- Empty comparison: sample city suggestions and product explanation.
- Network errors and HTTP failures: friendly message; timeout after 8 seconds.
- Invalid JSON, API-declared errors, missing coordinates or incomplete forecast: handled without a traceback in the UI.
- The API is not available offline. Search results are not silently replaced with stale or fabricated weather.

## Test data and tests

`test_data.csv` contains five **self-created illustrative** city records for UI or manual testing. Its sample temperatures and scores are not live and must not be presented as forecasts. Logic tests use small self-created in-memory fixtures. Run them with:

```bash
# Windows PowerShell
.venv\Scripts\python.exe -m unittest discover -s tests -v
# macOS/Linux
python -m unittest discover -s tests -v
```

## Breakdown

- `app.py` — Streamlit UI, state, filters, cards, chart, and exports.
- `api.py` — bounded HTTP client, geocoding and forecast validation.
- `insights.py` — pure scoring, filtering, text brief, and CSV export functions.
- `test_data.csv` — clearly labeled illustrative fixture data.
- `tests/` — deterministic tests for summaries, filter behavior, and brief output.

## Two-minute demo script

**0:00–0:20** — “Weather Scout turns a city name into a live forecast comparison. It uses Open-Meteo, so there is no API key to configure.”

**0:20–0:50** — Add Lisbon, Tokyo, and Cape Town. Point out that the current conditions and daily forecasts come from the live API.

**0:50–1:20** — Move the rain filter to 30%. Explain that destinations are filtered and sorted using the transparent comfort heuristic; point out the suggested day and packing tip.

**1:20–1:45** — Open a daily forecast, show the highs/lows chart, then download the text brief and CSV.

**1:45–2:00** — Mention the empty-search, no-result, duplicate, timeout, and network-error handling. Note that the CSV sample data is illustrative, not live.

## Next steps

1. Add a date-range selector and historical averages to compare seasonal expectations.
2. Add an accessible map and unit preferences (°F / °C).
3. Add a small retry/backoff and optional short cache while displaying the timestamp and stale-data status clearly.
4. Add UI-level tests and deploy to Streamlit Community Cloud after reviewing API terms and secrets/configuration.

## Limitations

Forecast availability and precision vary by location. Geocoding returns up to ten matches for manual selection; obscure places may still need a country or region qualifier. Current conditions are model-derived, not an on-site instrument reading. No deployment or hosted URL is included.
