"""Pure functions for filtering, scoring, and summarising forecast records."""
from __future__ import annotations

import csv
from io import StringIO
from typing import Any


def summarize_forecast(record: dict[str, Any]) -> dict[str, Any]:
    daily = record["daily"]
    highs = [float(v) for v in daily["temperature_2m_max"]]
    lows = [float(v) for v in daily["temperature_2m_min"]]
    rain = [float(v or 0) for v in daily["precipitation_probability_max"]]
    rain_mm = [float(v or 0) for v in daily.get("precipitation_sum", [0] * len(highs))]
    # Transparent heuristic for outdoor comfort: mild highs and fewer wet days score better.
    comfort = sum(max(0, 100 - abs(high - 22) * 4 - probability * 0.55) for high, probability in zip(highs, rain)) / len(highs)
    wet_days = sum(probability >= 50 for probability in rain)
    best_index = min(range(len(highs)), key=lambda i: rain[i] * 0.7 + abs(highs[i] - 22) * 1.2)
    if wet_days == 0:
        advice = "Good outdoor window: no day in this forecast crosses the 50% rain-probability mark."
    elif wet_days >= len(highs) / 2:
        advice = "Pack rain protection: several forecast days have a 50% or higher rain probability."
    else:
        advice = "Choose a drier day for outdoor plans and keep a light rain layer handy."
    return {"avg_high": sum(highs) / len(highs), "avg_low": sum(lows) / len(lows),
            "avg_rain_probability": sum(rain) / len(rain), "total_rain_mm": sum(rain_mm),
            "wet_days": wet_days, "comfort_score": round(comfort), "best_day": daily["time"][best_index],
            "advice": advice}


def filter_records(records: list[dict[str, Any]], min_high: float, max_rain_probability: float) -> list[dict[str, Any]]:
    matches = []
    for record in records:
        summary = summarize_forecast(record)
        if summary["avg_high"] >= min_high and summary["avg_rain_probability"] <= max_rain_probability:
            matches.append({**record, "summary": summary})
    return sorted(matches, key=lambda item: (-item["summary"]["comfort_score"], item["place"]["name"]))


def make_brief(records: list[dict[str, Any]]) -> str:
    if not records:
        return "Weather Scout comparison brief\n\nNo destinations match the selected filters. Adjust the temperature or rain filters and try again.\n"
    ranked = sorted(records, key=lambda item: item["summary"]["comfort_score"], reverse=True)
    lines = ["WEATHER SCOUT | DESTINATION COMPARISON", "Generated from live Open-Meteo forecasts", ""]
    for index, item in enumerate(ranked, start=1):
        p, s = item["place"], item["summary"]
        location = ", ".join(x for x in (p.get("name"), p.get("admin1"), p.get("country")) if x)
        lines += [f"{index}. {location}", f"   Comfort score: {s['comfort_score']}/100 | Avg high: {s['avg_high']:.1f}°C | Avg rain chance: {s['avg_rain_probability']:.0f}%",
                  f"   Rain total: {s['total_rain_mm']:.1f} mm | Drier mild day: {s['best_day']}", f"   Tip: {s['advice']}", ""]
    lines += ["Method: comfort score is a simple comparison heuristic, not an official forecast product.",
              "Source: Open-Meteo (https://open-meteo.com/en/docs)"]
    return "\n".join(lines)


def comparison_rows(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Convert filtered forecast records to a stable, export-friendly schema."""
    rows = []
    for item in records:
        p, c, s = item["place"], item["current"], item["summary"]
        rows.append({"city": p["name"], "region": p.get("admin1", ""), "country": p.get("country", ""),
                     "current_temp_c": c["temperature_2m"], "avg_high_c": round(s["avg_high"], 1),
                     "avg_rain_probability_pct": round(s["avg_rain_probability"]), "rain_total_mm": round(s["total_rain_mm"], 1),
                     "comfort_score": s["comfort_score"], "suggested_day": s["best_day"]})
    return rows


def make_csv(records: list[dict[str, Any]]) -> str:
    """Serialize comparison rows with a stable header, including for zero rows."""
    fields = ["city", "region", "country", "current_temp_c", "avg_high_c", "avg_rain_probability_pct",
              "rain_total_mm", "comfort_score", "suggested_day"]
    output = StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(comparison_rows(records))
    return output.getvalue()
