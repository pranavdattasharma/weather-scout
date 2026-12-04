"""Small, defensive client for Open-Meteo's public geocoding and forecast APIs."""
from __future__ import annotations

from datetime import date
from typing import Any

import requests

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
TIMEOUT_SECONDS = 8


class WeatherApiError(Exception):
    """Safe, user-displayable API error."""


def _get_json(url: str, params: dict[str, Any]) -> dict[str, Any]:
    try:
        response = requests.get(url, params=params, timeout=TIMEOUT_SECONDS)
        response.raise_for_status()
        data = response.json()
    except requests.Timeout as exc:
        raise WeatherApiError("The weather service took too long to respond. Try again in a moment.") from exc
    except ValueError as exc:
        raise WeatherApiError("The weather service returned an unreadable response.") from exc
    except requests.HTTPError as exc:
        raise WeatherApiError("The weather service could not complete this request. Try again shortly.") from exc
    except requests.RequestException as exc:
        raise WeatherApiError("Could not reach the weather service. Check your connection and try again.") from exc
    if not isinstance(data, dict):
        raise WeatherApiError("The weather service returned an unexpected response.")
    if data.get("error"):
        raise WeatherApiError(str(data.get("reason", "The weather service rejected this request.")))
    return data


def search_cities(query: str, limit: int = 10) -> list[dict[str, Any]]:
    """Return selectable geocoding matches instead of silently choosing the first."""
    query = query.strip() if isinstance(query, str) else ""
    if len(query) < 2 or len(query) > 80:
        return []
    if not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100")
    payload = _get_json(GEOCODING_URL, {"name": query, "count": limit, "language": "en", "format": "json"})
    results = payload.get("results") or []
    if not isinstance(results, list):
        raise WeatherApiError("The location service returned an unexpected result list.")
    places = []
    for place in results:
        if not isinstance(place, dict):
            continue
        latitude, longitude = place.get("latitude"), place.get("longitude")
        if not isinstance(latitude, (float, int)) or isinstance(latitude, bool) or not isinstance(longitude, (float, int)) or isinstance(longitude, bool):
            continue
        if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
            continue
        if place.get("id") is None or not place.get("name"):
            continue
        places.append(place)
    return places


def place_label(place: dict[str, Any]) -> str:
    """Make similarly named results distinguishable in the location picker."""
    location = ", ".join(str(place[key]) for key in ("name", "admin1", "country") if place.get(key))
    feature_code = str(place.get("feature_code", "")).upper()
    if feature_code == "PCLI":
        kind = "country"
    elif feature_code.startswith("PPL"):
        kind = "city / populated place"
    elif feature_code.startswith("ADM"):
        kind = "administrative area"
    else:
        kind = "location"
    return f"{location} · {kind}"


def get_forecast(place: dict[str, Any], days: int = 7) -> dict[str, Any]:
    if not 1 <= days <= 7:
        raise ValueError("days must be between 1 and 7")
    payload = _get_json(FORECAST_URL, {
        "latitude": place["latitude"], "longitude": place["longitude"],
        "current": "temperature_2m,apparent_temperature,relative_humidity_2m,precipitation,weather_code,wind_speed_10m",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,precipitation_sum",
        "forecast_days": days, "timezone": "auto",
    })
    current = payload.get("current")
    daily = payload.get("daily")
    if not isinstance(current, dict) or not isinstance(daily, dict) or not daily.get("time"):
        raise WeatherApiError("The weather service returned incomplete forecast data.")
    current_fields = ("temperature_2m", "apparent_temperature", "relative_humidity_2m", "precipitation", "weather_code", "wind_speed_10m")
    daily_fields = ("weather_code", "temperature_2m_max", "temperature_2m_min", "precipitation_probability_max", "precipitation_sum")
    if any(not isinstance(current.get(field), (float, int)) for field in current_fields):
        raise WeatherApiError("The weather service returned incomplete current conditions.")
    if any(not isinstance(daily.get(field), list) or len(daily[field]) != len(daily["time"]) for field in daily_fields):
        raise WeatherApiError("The weather service returned incomplete daily forecast data.")
    return {"place": place, "current": current, "daily": daily, "units": payload.get("current_units", {}),
            "daily_units": payload.get("daily_units", {}), "timezone": payload.get("timezone", "local time"),
            "fetched_on": date.today().isoformat()}
