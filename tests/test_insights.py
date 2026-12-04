import unittest

from insights import comparison_rows, filter_records, make_brief, make_csv, summarize_forecast


def sample(name="Lisbon", highs=None, rain=None):
    highs = highs or [22, 24, 21]
    rain = rain or [10, 20, 15]
    return {"place": {"name": name, "country": "Portugal"}, "current": {"temperature_2m": 20},
            "daily": {"time": ["2026-12-04", "2026-12-05", "2026-12-06"],
                      "temperature_2m_max": highs, "temperature_2m_min": [15, 16, 14],
                      "precipitation_probability_max": rain, "precipitation_sum": [0, 1, 0.2]}}


class InsightTests(unittest.TestCase):
    def test_summary_has_score_and_practical_advice(self):
        result = summarize_forecast(sample())
        self.assertGreaterEqual(result["comfort_score"], 0)
        self.assertLessEqual(result["comfort_score"], 100)
        self.assertIn("outdoor", result["advice"].lower())

    def test_filters_on_both_criteria_and_ranks(self):
        items = filter_records([sample("Dry"), sample("Hot", [35, 35, 35], [90, 90, 90])], 10, 40)
        self.assertEqual([i["place"]["name"] for i in items], ["Dry"])

    def test_empty_brief_is_helpful(self):
        self.assertIn("No destinations", make_brief([]))

    def test_brief_contains_ranked_destination_and_source(self):
        item = sample()
        item["summary"] = summarize_forecast(item)
        brief = make_brief([item])
        self.assertIn("Lisbon", brief)
        self.assertIn("Open-Meteo", brief)

    def test_csv_has_stable_header_for_empty_export(self):
        csv_text = make_csv([])
        self.assertEqual(csv_text.splitlines(), ["city,region,country,current_temp_c,avg_high_c,avg_rain_probability_pct,rain_total_mm,comfort_score,suggested_day"])

    def test_csv_export_contains_summary_values(self):
        item = sample()
        item["summary"] = summarize_forecast(item)
        rows = comparison_rows([item])
        csv_text = make_csv([item])
        self.assertEqual(rows[0]["city"], "Lisbon")
        self.assertIn("Lisbon,,Portugal,20,22.3,15,1.2,", csv_text)

    def test_filter_includes_exact_thresholds(self):
        records = filter_records([sample("At threshold", [22, 22, 22], [10, 20, 30])], 22, 20)
        self.assertEqual(len(records), 1)


if __name__ == "__main__":
    unittest.main()
