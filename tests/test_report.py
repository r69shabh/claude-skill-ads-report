import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
SCRIPT = ROOT / "ads-weekly-report/scripts/report.py"


class ReportTests(unittest.TestCase):
    def run_report(self, current, *options):
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(current), "--currency", "USD", *map(str, options)],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_meta_comparison_matches_sample_report(self):
        result = self.run_report(
            EXAMPLES / "meta-current-synthetic.csv",
            "--previous",
            EXAMPLES / "meta-previous-synthetic.csv",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        for line in (
            "| Spend | USD 1,200.00 | USD 1,000.00 | +20.0% |",
            "| ROAS | 3.20× | 3.00× | +6.7% |",
            "| CPA | USD 20.00 | USD 20.00 | +0.0% |",
            "| CTR | 3.00% | 2.50% | +0.50 pp |",
            "- Top: Brand Search Retargeting (4.50× ROAS)",
            "- Bottom: New Audience Test (1.58× ROAS)",
        ):
            self.assertIn(line, result.stdout)
        self.assertEqual(result.stdout, (EXAMPLES / "report.md").read_text(encoding="utf-8"))
        self.assertEqual(sum(line.startswith(("1. ", "2. ", "3. "))
                             for line in result.stdout.splitlines()), 3)

    def test_google_preamble_totals_and_single_period(self):
        result = self.run_report(EXAMPLES / "google-current-synthetic.csv")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("| Spend | USD 500.00 | n/a | n/a |", result.stdout)
        self.assertIn("| ROAS | 4.00× | n/a | n/a |", result.stdout)
        self.assertIn("| CPA | USD 14.71 | n/a | n/a |", result.stdout)
        self.assertIn("| CTR | 3.39% | n/a | n/a |", result.stdout)
        self.assertIn("No previous export supplied", result.stdout)
        self.assertNotIn("Total: Campaigns", result.stdout)

    def test_rejects_export_without_conversion_value(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "incomplete.csv"
            path.write_text("Campaign,Spend,Impressions,Clicks,Conversions\nBrand,10,40,2,1\n")
            result = self.run_report(path)
        self.assertEqual(result.returncode, 2)
        self.assertIn("add a column for value", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_all_zero_ad_metrics_are_not_invented(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "no-spend.csv"
            path.write_text("Campaign,Ad,Spend,Impressions,Clicks,Conversions,Conversion Value\n"
                            "Brand,Test,0,0,0,0,0\n")
            result = self.run_report(path)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Level: Ad", result.stdout)
        for metric in ("ROAS", "CPA", "CTR"):
            self.assertIn(f"| {metric} | n/a | n/a | n/a |", result.stdout)
        self.assertIn("no entities with spend", result.stdout)

    def test_rejects_mismatched_click_bases(self):
        result = self.run_report(
            EXAMPLES / "google-current-synthetic.csv",
            "--previous",
            EXAMPLES / "meta-previous-synthetic.csv",
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("same reporting level and click column", result.stderr)


if __name__ == "__main__":
    unittest.main()
