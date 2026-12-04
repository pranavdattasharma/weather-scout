from __future__ import annotations

import pandas as pd
import streamlit as st

from api import WeatherApiError, get_forecast, place_label, search_cities
from insights import filter_records, make_brief, make_csv

st.set_page_config(page_title="Weather Scout", page_icon="🌤️", layout="wide")

if "records" not in st.session_state:
    st.session_state.records = []
if "place_candidates" not in st.session_state:
    st.session_state.place_candidates = []

st.caption("LIVE FORECAST · DESTINATION PLANNER")
st.title("Weather Scout")
st.write("Compare the week ahead across destinations. Find a comfortable window and take a shareable brief with you.")

with st.sidebar:
    st.header("Plan your comparison")
    query = st.text_input("Search a city", placeholder="e.g. Lisbon, Tokyo", max_chars=80)
    if st.session_state.get("candidate_query") != query:
        st.session_state.place_candidates = []
    if st.button("Search locations", type="primary", width="stretch"):
        if len(query.strip()) < 2:
            st.warning("Enter at least 2 characters for a city name.")
            st.session_state.place_candidates = []
        elif len(st.session_state.records) >= 5:
            st.warning("Compare up to 5 destinations at a time. Remove one to add another.")
            st.session_state.place_candidates = []
        else:
            try:
                st.session_state.place_candidates = search_cities(query)
                st.session_state.candidate_query = query
                if not st.session_state.place_candidates:
                    st.warning("No matching location found. Try a city name, or add a country/region such as ‘Paris, France’.")
                else:
                    st.session_state["place_choice"] = st.session_state.place_candidates[0]["id"]
                    st.caption("Choose the intended match below. Add a country or region to narrow the results.")
            except WeatherApiError as exc:
                st.session_state.place_candidates = []
                st.error(str(exc))
    if st.session_state.place_candidates:
        labels = {place["id"]: place_label(place) for place in st.session_state.place_candidates}
        chosen_id = st.selectbox("Choose the intended location", options=list(labels), format_func=lambda key: labels[key], key="place_choice")
        if st.button("Add selected location", width="stretch"):
            place = next((item for item in st.session_state.place_candidates if item["id"] == chosen_id), None)
            if place is None:
                st.warning("Select a location from the search results first.")
            elif any(r["place"].get("id") == place.get("id") for r in st.session_state.records):
                st.info("That destination is already in your comparison.")
            elif len(st.session_state.records) >= 5:
                st.warning("Compare up to 5 destinations at a time. Remove one to add another.")
            else:
                try:
                    st.session_state.records.append(get_forecast(place))
                    st.session_state.place_candidates = []
                    st.success(f"Added {place['name']}.")
                except WeatherApiError as exc:
                    st.error(str(exc))
    if st.button("Clear comparison", width="stretch"):
        st.session_state.records = []
        st.rerun()
    st.divider()
    st.caption("Open-Meteo live data · No API key · Forecasts can change")

left, right = st.columns([1, 1])
with left:
    min_high = st.slider("Minimum average daytime high (°C)", -10, 40, 10)
with right:
    max_rain = st.slider("Maximum average rain probability (%)", 0, 100, 100)

filtered = filter_records(st.session_state.records, min_high, max_rain)
if not st.session_state.records:
    st.info("Start with a city in the sidebar. Try Lisbon, Tokyo, Cape Town, Vancouver, or Bengaluru.")
    st.markdown("**What you’ll get:** current conditions, a 7-day forecast, a transparent comfort score, and a practical rain and timing tip.")
elif not filtered:
    st.warning("No saved destinations match both filters. Widen the ranges to see your comparison again.")
else:
    best = filtered[0]
    st.subheader("Your best match")
    st.success(f"{best['place']['name']} leads with a comfort score of {best['summary']['comfort_score']}/100. {best['summary']['advice']}")
    st.subheader("Destination snapshot")
    cards = st.columns(len(filtered))
    for col, item in zip(cards, filtered):
        p, c, s = item["place"], item["current"], item["summary"]
        with col:
            st.markdown(f"### {p['name']}")
            st.caption(", ".join(x for x in (p.get("admin1"), p.get("country")) if x))
            st.metric("Right now", f"{c['temperature_2m']:.1f} °C", f"Feels {c['apparent_temperature']:.1f} °C")
            st.metric("Comfort score", f"{s['comfort_score']}/100", f"{s['wet_days']} wetter day(s)")
            st.caption(f"Avg high {s['avg_high']:.1f} °C · Avg rain chance {s['avg_rain_probability']:.0f}%")
            st.caption(f"Suggested day: {s['best_day']}")
            st.write(s["advice"])
    st.subheader("Seven-day outlook")
    for item in filtered:
        p, d = item["place"], item["daily"]
        with st.expander(f"{p['name']} · daily details", expanded=False):
            frame = pd.DataFrame({"Date": d["time"], "High °C": d["temperature_2m_max"], "Low °C": d["temperature_2m_min"],
                                  "Rain chance %": d["precipitation_probability_max"], "Rain mm": d["precipitation_sum"]})
            st.dataframe(frame, width="stretch", hide_index=True, alt=f"Daily temperature and rainfall forecast for {p['name']}")
            st.line_chart(frame.set_index("Date")[["High °C", "Low °C"]], alt=f"Forecast highs and lows for {p['name']} over seven days")
    st.subheader("Copy or download your brief")
    brief = make_brief(filtered)
    st.code(brief, language=None)
    st.download_button("Download comparison brief (.txt)", brief, file_name="weather-scout-brief.txt", mime="text/plain")
    st.download_button("Download data (.csv)", make_csv(filtered), file_name="weather-scout-comparison.csv", mime="text/csv")
    st.caption(f"Local forecast timezone: {filtered[0]['timezone']} · Comparison heuristic is directional, not a guarantee.")

st.divider()
st.caption("Weather Scout · A small, live-data planning tool built with Open-Meteo")
