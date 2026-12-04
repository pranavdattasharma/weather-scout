import unittest
from unittest.mock import Mock, patch

import requests

from api import WeatherApiError, get_forecast, place_label, search_cities


class ApiTests(unittest.TestCase):
    def test_short_query_is_rejected_without_network(self):
        with patch("api.requests.get") as get:
            self.assertEqual(search_cities(" "), [])
            self.assertEqual(search_cities("x"), [])
            get.assert_not_called()

    def test_no_geocoding_results_returns_empty_list(self):
        response = Mock()
        response.json.return_value = {"results": []}
        with patch("api.requests.get", return_value=response):
            self.assertEqual(search_cities("No Such Place"), [])

    def test_timeout_has_friendly_error(self):
        with patch("api.requests.get", side_effect=requests.Timeout):
            with self.assertRaisesRegex(WeatherApiError, "too long"):
                search_cities("Lisbon")

    def test_network_error_has_friendly_error(self):
        with patch("api.requests.get", side_effect=requests.ConnectionError):
            with self.assertRaisesRegex(WeatherApiError, "Check your connection"):
                search_cities("Lisbon")

    def test_invalid_json_has_friendly_error(self):
        response = Mock()
        response.raise_for_status.return_value = None
        response.json.side_effect = ValueError("bad json")
        with patch("api.requests.get", return_value=response):
            with self.assertRaisesRegex(WeatherApiError, "unreadable response"):
                search_cities("Lisbon")

    def test_multiple_search_matches_are_returned_and_labeled(self):
        response = Mock()
        response.json.return_value = {"results": [
            {"id": 1, "name": "Paris", "latitude": 48.8, "longitude": 2.3, "admin1": "Ile-de-France", "country": "France", "feature_code": "PPLC"},
            {"id": 2, "name": "Paris", "latitude": 33.7, "longitude": -95.5, "admin1": "Texas", "country": "United States", "feature_code": "PPL"},
        ]}
        with patch("api.requests.get", return_value=response) as get:
            places = search_cities("  Paris  ")
        self.assertEqual([place["id"] for place in places], [1, 2])
        self.assertIn("France", place_label(places[0]))
        self.assertIn("city / populated place", place_label(places[1]))
        self.assertEqual(get.call_args.kwargs["params"]["count"], 10)
        self.assertEqual(get.call_args.kwargs["params"]["name"], "Paris")

    def test_country_match_is_explicitly_labeled(self):
        self.assertEqual(place_label({"name": "Uganda", "feature_code": "PCLI"}), "Uganda · country")

    def test_invalid_coordinates_are_skipped(self):
        response = Mock()
        response.json.return_value = {"results": [
            {"id": 1, "name": "Bad", "latitude": 105, "longitude": 0},
            {"id": 2, "name": "Good", "latitude": 10, "longitude": 20},
        ]}
        with patch("api.requests.get", return_value=response):
            places = search_cities("Good")
        self.assertEqual([place["name"] for place in places], ["Good"])

    def test_search_limit_is_validated(self):
        with self.assertRaises(ValueError):
            search_cities("Paris", 0)

    def test_http_error_has_friendly_message(self):
        response = Mock()
        response.raise_for_status.side_effect = requests.HTTPError("server returned 503")
        with patch("api.requests.get", return_value=response):
            with self.assertRaisesRegex(WeatherApiError, "could not complete"):
                search_cities("Lisbon")

    def test_api_error_payload_is_reported(self):
        response = Mock()
        response.json.return_value = {"error": True, "reason": "Invalid parameter"}
        with patch("api.requests.get", return_value=response):
            with self.assertRaisesRegex(WeatherApiError, "Invalid parameter"):
                search_cities("Lisbon")

    def test_unexpected_results_shape_is_reported(self):
        response = Mock()
        response.json.return_value = {"results": {"name": "Lisbon"}}
        with patch("api.requests.get", return_value=response):
            with self.assertRaisesRegex(WeatherApiError, "unexpected result list"):
                search_cities("Lisbon")

    def test_incomplete_forecast_has_friendly_error(self):
        with patch("api._get_json", return_value={"current": {}, "daily": {"time": ["2026-12-04"]}}):
            with self.assertRaisesRegex(WeatherApiError, "incomplete"):
                get_forecast({"latitude": 38.7, "longitude": -9.1})

    def test_forecast_validates_day_range_before_request(self):
        with patch("api._get_json") as get:
            for days in (0, 8):
                with self.assertRaises(ValueError):
                    get_forecast({"latitude": 38.7, "longitude": -9.1}, days)
            get.assert_not_called()

    def test_complete_forecast_payload_is_returned(self):
        current = {key: value for key, value in {
            "temperature_2m": 20, "apparent_temperature": 20, "relative_humidity_2m": 50,
            "precipitation": 0, "weather_code": 1, "wind_speed_10m": 5,
        }.items()}
        daily = {"time": ["2026-12-04"], "weather_code": [1], "temperature_2m_max": [22],
                 "temperature_2m_min": [12], "precipitation_probability_max": [5], "precipitation_sum": [0]}
        with patch("api._get_json", return_value={"current": current, "daily": daily, "timezone": "Europe/Lisbon"}):
            result = get_forecast({"id": 1, "name": "Lisbon", "latitude": 38.7, "longitude": -9.1}, 1)
        self.assertEqual(result["timezone"], "Europe/Lisbon")
        self.assertEqual(result["daily"]["time"], ["2026-12-04"])

    def test_forecast_rejects_mismatched_daily_lengths(self):
        current = {"temperature_2m": 20, "apparent_temperature": 20, "relative_humidity_2m": 50,
                   "precipitation": 0, "weather_code": 1, "wind_speed_10m": 5}
        daily = {"time": ["2026-12-04"], "weather_code": [1], "temperature_2m_max": [],
                 "temperature_2m_min": [12], "precipitation_probability_max": [5], "precipitation_sum": [0]}
        with patch("api._get_json", return_value={"current": current, "daily": daily}):
            with self.assertRaisesRegex(WeatherApiError, "incomplete daily"):
                get_forecast({"latitude": 38.7, "longitude": -9.1}, 1)


if __name__ == "__main__":
    unittest.main()
