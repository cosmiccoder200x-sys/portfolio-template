import datetime as dt
import unittest
from unittest.mock import patch
from collect_activity import parse_calendar, refresh, languages, REPOS


class ActivityTests(unittest.TestCase):
    def calendar(self):
        today = dt.datetime.now(dt.timezone.utc).date()
        days = [today - dt.timedelta(days=i) for i in range(364, -1, -1)]
        return '<h2>365 contributions in the last year</h2>' + ''.join(
            f'<td data-date="{day}" id="day-{i}"></td><tool-tip for="day-{i}">1 contribution on {day}</tool-tip>'
            for i, day in enumerate(days))

    def test_calendar(self):
        result = parse_calendar(self.calendar())
        self.assertEqual(len(result), 365)
        self.assertEqual(sum(x["count"] for x in result), 365)

    def test_incomplete_calendar(self):
        with self.assertRaises(ValueError):
            parse_calendar(self.calendar().replace('1 contribution', 'Unknown', 1))

    def test_total_mismatch(self):
        with self.assertRaises(ValueError):
            parse_calendar(self.calendar().replace('365 contributions', '366 contributions', 1))

    def test_failed_refresh_keeps_data(self):
        data = {"languages": {"items": [{"name": "Python", "bytes": 15}]}}
        def fail():
            raise RuntimeError("offline")
        self.assertFalse(refresh(data, "languages", fail))
        self.assertEqual(data["languages"]["items"][0]["bytes"], 15)

    @patch("collect_activity.api", side_effect=[{"Python": 8, "JavaScript": 4}, {"Python": 10}])
    def test_language_sums(self, _):
        self.assertEqual(languages(REPOS[:2]), [{"name": "Python", "bytes": 18}, {"name": "JavaScript", "bytes": 4}])


if __name__ == "__main__":
    unittest.main()
