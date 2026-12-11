import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from build_dashboard import Sources, build_status_by_year  # noqa: E402
from disclosure import (differencing_findings, publish_series, single_release_findings,  # noqa: E402
                        suppress_row)


def sources(completed, canceled, noshow, year=2024):
    rows = ([("Completed", f"{year}-03-01")] * completed + [("Canceled", f"{year}-03-02")] * canceled
            + [("No Show", f"{year}-03-03")] * noshow)
    df = pd.DataFrame(rows, columns=["status", "visit_date"])
    df["visit_date"] = pd.to_datetime(df["visit_date"])
    empty = pd.DataFrame(columns=["status", "visit_date"])
    return Sources(a=pd.DataFrame(), b=empty, c=df)


class DisclosureTests(unittest.TestCase):
    def test_cell_suppression_alone_leaks_the_lone_small_cell(self):
        pub = suppress_row({"Completed": 8, "Canceled": 6, "No Show": 2}, "cell")
        self.assertEqual(single_release_findings(pub), ["No Show recoverable as 2"])

    def test_complementary_suppression_closes_it(self):
        pub = suppress_row({"Completed": 8, "Canceled": 6, "No Show": 2}, "complement")
        self.assertEqual(pub["suppressed"], ["Canceled", "No Show"])
        self.assertEqual(single_release_findings(pub), [])

    def test_true_zero_is_not_marked_suppressed(self):
        pub = suppress_row({"Completed": 20, "Canceled": 6, "No Show": 0}, "complement")
        self.assertEqual(pub["suppressed"], [])
        self.assertEqual(single_release_findings(pub), [])

    def test_dashboard_status_rows_use_complementary_suppression(self):
        row = build_status_by_year(sources(8, 6, 2))[0]
        self.assertEqual(row["total"], 16)
        self.assertEqual(row["suppressed"], ["Canceled", "No Show"])
        shown = sum(row[c] for c in ("Completed", "Canceled", "No Show") if c not in row["suppressed"])
        self.assertGreaterEqual(row["total"] - shown, 5, "hidden cells only recoverable as a group of at least K")

    def test_differencing_detected_and_frozen_policy_prevents_it(self):
        r1 = publish_series({"jan": 40}, None, "cell")
        self.assertEqual(differencing_findings(r1, publish_series({"jan": 43}, r1, "cell")), ["jan changed by 3"])
        self.assertEqual(differencing_findings(r1, publish_series({"jan": 43}, r1, "frozen")), [])
        self.assertEqual(publish_series({"jan": 49}, r1, "frozen")["jan"], 49, "revisions of at least K publish")


if __name__ == "__main__":
    unittest.main()
