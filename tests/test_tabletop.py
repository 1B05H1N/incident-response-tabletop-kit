from __future__ import annotations

import copy
import io
import json
import shutil
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from ir_tabletop.cli import main
from ir_tabletop.core import (
    ValidationError,
    generate_packet,
    load_scenario,
    validate_scenario,
)


ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = ROOT / "scenarios"
WORK = ROOT / "tests" / ".test-work"


class ScenarioValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario = load_scenario(SCENARIOS / "credential-exposure.json")

    def tearDown(self) -> None:
        shutil.rmtree(WORK, ignore_errors=True)

    def test_all_bundled_scenarios_are_valid(self) -> None:
        files = sorted(SCENARIOS.glob("*.json"))
        self.assertGreaterEqual(len(files), 3)
        for path in files:
            with self.subTest(path=path.name):
                self.assertEqual(validate_scenario(load_scenario(path)), [])

    def test_rejects_non_increasing_timeline(self) -> None:
        scenario = copy.deepcopy(self.scenario)
        scenario["timeline"][1]["minute"] = scenario["timeline"][0]["minute"]
        errors = validate_scenario(scenario)
        self.assertIn(
            "timeline[1].minute: must be greater than the previous minute", errors
        )

    def test_rejects_boolean_duration(self) -> None:
        scenario = copy.deepcopy(self.scenario)
        scenario["estimated_duration_minutes"] = True
        self.assertIn(
            "estimated_duration_minutes: must be an integer from 15 to 480",
            validate_scenario(scenario),
        )

    def test_rejects_duplicate_json_keys(self) -> None:
        WORK.mkdir(parents=True, exist_ok=True)
        path = WORK / "duplicate.json"
        path.write_text('{"schema_version":"1.0","schema_version":"1.0"}', encoding="utf-8")
        with self.assertRaisesRegex(ValidationError, "duplicate JSON key"):
            load_scenario(path)

    def test_reports_file_not_found(self) -> None:
        with self.assertRaisesRegex(ValidationError, "file not found"):
            load_scenario(WORK / "missing.json")


class PacketGenerationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario = load_scenario(SCENARIOS / "ransomware-detection.json")

    def test_packet_contains_operational_sections(self) -> None:
        packet = generate_packet(self.scenario)
        for text in (
            "# Ransomware Signal in a Fictional File Service",
            "## Objectives",
            "### Minute 0 — Inject",
            "## Decision points",
            "## Severity and timeline worksheet",
            "## Hotwash prompts",
        ):
            with self.subTest(text=text):
                self.assertIn(text, packet)

    def test_packet_rejects_invalid_scenario(self) -> None:
        scenario = copy.deepcopy(self.scenario)
        scenario["severity"] = "extreme"
        with self.assertRaisesRegex(ValidationError, "cannot generate packet"):
            generate_packet(scenario)


class CommandLineTests(unittest.TestCase):
    def tearDown(self) -> None:
        shutil.rmtree(WORK, ignore_errors=True)

    def test_validate_directory_succeeds(self) -> None:
        stdout = io.StringIO()
        stderr = io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            result = main(["validate", str(SCENARIOS)])
        self.assertEqual(result, 0, stderr.getvalue())
        self.assertEqual(stdout.getvalue().count("OK:"), 3)

    def test_generate_writes_packet_and_creates_parent(self) -> None:
        output = WORK / "nested" / "packet.md"
        stdout = io.StringIO()
        stderr = io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            result = main(
                [
                    "generate",
                    str(SCENARIOS / "third-party-outage.json"),
                    "--output",
                    str(output),
                ]
            )
        self.assertEqual(result, 0, stderr.getvalue())
        packet = output.read_text(encoding="utf-8")
        self.assertIn("# Ambiguous Failure at a Fictional Service Provider", packet)
        self.assertTrue(json.loads(
            (SCENARIOS / "third-party-outage.json").read_text(encoding="utf-8")
        ))

    def test_validate_reports_all_invalid_files(self) -> None:
        WORK.mkdir(parents=True, exist_ok=True)
        invalid = WORK / "invalid.json"
        invalid.write_text("{}", encoding="utf-8")
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr:
            result = main(["validate", str(invalid)])
        self.assertEqual(result, 1)
        self.assertIn("is invalid", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
