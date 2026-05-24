import unittest
from pathlib import Path

from cass_v_for_codex import SECTION_ORDER, analyze_task, render_report


ROOT = Path(__file__).resolve().parents[1]


class AgentTests(unittest.TestCase):
    def test_section_order_is_stable(self):
        report = render_report(analyze_task("Build a small CLI. No network calls."))
        headings = [
            line.removeprefix("## ")
            for line in report.splitlines()
            if line.startswith("## ")
        ]

        self.assertEqual(headings, SECTION_ORDER)

    def test_detects_basic_drift_risks(self):
        report = analyze_task(
            "Refactor the whole app and make it production ready with a dashboard. "
            "Keep behavior unchanged."
        )

        joined = "\n".join(report.drift_risks)
        self.assertIn("Overbuilding", joined)
        self.assertIn("Broad refactor", joined)

    def test_no_network_or_api_needed_for_bounded_prompt(self):
        report = analyze_task(
            "Create a plain Python CLI. No network calls. No API keys. "
            "Include one test."
        )

        self.assertTrue(any("No network calls" in item for item in report.constraints))
        self.assertIn("Proceed", report.final_judgment)

    def test_local_scope_guard_keeps_standalone_repo_isolated(self):
        report = analyze_task(
            "Add Cass-V for Codex local scope guard. Keep the standalone repo "
            "isolated for v0.1. Do not modify workspace-level Codex skills yet."
        )

        joined = "\n".join(report.local_scope_guard)
        self.assertIn("Repo boundary", joined)
        self.assertIn("Workspace boundary", joined)
        self.assertIn("Isolation guard", joined)

    def test_example_snapshots_match_current_output(self):
        for name in ("bounded_task", "drift_prone_task"):
            prompt = (ROOT / "examples" / f"{name}.input.txt").read_text(encoding="utf-8")
            expected = (ROOT / "examples" / f"{name}.output.txt").read_text(encoding="utf-8").strip()

            self.assertEqual(render_report(analyze_task(prompt)), expected)


if __name__ == "__main__":
    unittest.main()
