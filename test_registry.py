import unittest
from collections import Counter
from datetime import date

from registry import by_unit, countries, load, sample_size, starts, unique


class TestRegistry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = load()
        cls.by_id = {t["RCT_ID"]: t for t in cls.rows}

    def test_duplicate_ids(self):
        row = {"id": "a", "value": "1"}
        self.assertEqual(unique([row, row.copy()], "id"), {"a": row})
        for second in [dict(row, value="2"), dict(row, id="")]:
            with self.assertRaises(ValueError):
                unique([row, second], "id")
        self.assertEqual(len(self.rows), 10055)
        self.assertEqual(len(self.by_id), len(self.rows))

    def test_start_dates(self):
        days, counts = starts(self.rows)
        self.assertEqual((days[0], counts[0]), (date(2010, 1, 1), 17))
        self.assertEqual((days[-1], counts[-1]), (date(2026, 1, 1), 9751))
        before = [n for day, n in zip(days, counts) if day.year < 2016]
        self.assertEqual(before[-1], 1097)
        self.assertEqual(len(self.rows) - counts[-1], 304)

    def test_countries(self):
        # Two Indian locations contribute one trial to India.
        trial = self.by_id["AEARCTR-0000013"]
        self.assertEqual(trial["countries"], {"India"})
        totals, located, multiple = countries(self.rows)
        self.assertEqual((located, multiple), (9016, 407))
        self.assertEqual(totals["United States of America"], 2205)
        self.assertEqual(totals["India"], 592)
        self.assertEqual(totals["China"], 381)
        self.assertEqual(totals.most_common(5)[3][1], 387)
        self.assertGreater(sum(totals.values()), located)

    def test_only_full_matches(self):
        self.assertEqual(
            sample_size("1,234 students", "1234.0"),
            (1234, "students", "matched"),
        )
        for text in [
            "2.000 students",
            "2-5 teachers",
            "2,5 million",
            "2 000",
            "2x5",
            "2 per class",
            "2 million",
            "2,000 students",
        ]:
            result = sample_size(text, "2")
            self.assertEqual(result, (None, "", "needs review"))
        self.assertEqual(sample_size("25", ""), (None, "", "uncoded"))

    def test_review_must_match_source(self):
        review = {
            "RCT_ID": "a",
            "planned": "3*72",
            "observations": "216",
            "unit": "",
            "reason": "Three groups of 72",
        }
        with self.assertRaises(ValueError):
            sample_size("3*73", "3", review)
        with self.assertRaises(ValueError):
            sample_size("3*72", "3", dict(review, observations="0"))

    def test_original_codes_remain_available(self):
        for key, old, n in [
            (150, 3, 3100),
            (376, 24, 24500),
            (850, 21, 1050),
            (2456, 14, 14000),
            (3640, 300000000, 300),
            (7130, 44, 44000),
            (14374, 3, 216),
        ]:
            t = self.by_id[f"AEARCTR-{key:07}"]
            self.assertEqual(float(t["saved"]), old)
            self.assertEqual(t["observations"], n)
            self.assertEqual(t["coding"], "reviewed")

    def test_coverage_and_units(self):
        self.assertEqual(
            Counter(row["coding"] for row in self.rows),
            {
                "uncoded": 4398,
                "matched": 4103,
                "reviewed": 30,
                "needs review": 1524,
            },
        )
        units = by_unit(self.rows)
        self.assertEqual(sum(n for _, n, _ in units), 2909)
        self.assertEqual(
            units[:5],
            [
                ("individuals", 901, 1400),
                ("students", 364, 1515.5),
                ("households", 330, 2400),
                ("participants", 172, 500),
                ("subjects", 102, 405),
            ],
        )
