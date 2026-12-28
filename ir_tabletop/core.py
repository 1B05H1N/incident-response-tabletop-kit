"""Scenario validation and Markdown packet generation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class ValidationError(ValueError):
    """Raised when a scenario file is malformed or does not match the schema."""


def _require_string(data: dict[str, Any], field: str, errors: list[str]) -> None:
    value = data.get(field)
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{field}: must be a non-empty string")


def _require_string_list(
    data: dict[str, Any], field: str, errors: list[str], *, nonempty: bool = True
) -> None:
    value = data.get(field)
    if not isinstance(value, list) or (nonempty and not value):
        qualifier = "non-empty " if nonempty else ""
        errors.append(f"{field}: must be a {qualifier}list")
        return
    for index, item in enumerate(value):
        if not isinstance(item, str) or not item.strip():
            errors.append(f"{field}[{index}]: must be a non-empty string")


def _validate_timeline(value: Any, errors: list[str]) -> None:
    if not isinstance(value, list) or not value:
        errors.append("timeline: must be a non-empty list")
        return
    previous_minutes: int | None = None
    for index, inject in enumerate(value):
        prefix = f"timeline[{index}]"
        if not isinstance(inject, dict):
            errors.append(f"{prefix}: must be an object")
            continue
        minute = inject.get("minute")
        if not isinstance(minute, int) or isinstance(minute, bool) or minute < 0:
            errors.append(f"{prefix}.minute: must be a non-negative integer")
        elif previous_minutes is not None and minute <= previous_minutes:
            errors.append(f"{prefix}.minute: must be greater than the previous minute")
        else:
            previous_minutes = minute
        for field in ("inject", "expected_discussion"):
            item = inject.get(field)
            if not isinstance(item, str) or not item.strip():
                errors.append(f"{prefix}.{field}: must be a non-empty string")
        evidence = inject.get("evidence", [])
        if not isinstance(evidence, list) or any(
            not isinstance(item, str) or not item.strip() for item in evidence
        ):
            errors.append(f"{prefix}.evidence: must be a list of non-empty strings")


def _validate_decision_points(value: Any, errors: list[str]) -> None:
    if not isinstance(value, list) or not value:
        errors.append("decision_points: must be a non-empty list")
        return
    for index, point in enumerate(value):
        prefix = f"decision_points[{index}]"
        if not isinstance(point, dict):
            errors.append(f"{prefix}: must be an object")
            continue
        for field in ("title", "prompt", "facilitator_notes"):
            item = point.get(field)
            if not isinstance(item, str) or not item.strip():
                errors.append(f"{prefix}.{field}: must be a non-empty string")
        choices = point.get("choices")
        if not isinstance(choices, list) or not choices:
            errors.append(f"{prefix}.choices: must be a non-empty list")
        elif any(
            not isinstance(choice, str) or not choice.strip() for choice in choices
        ):
            errors.append(f"{prefix}.choices: entries must be non-empty strings")


def validate_scenario(scenario: Any) -> list[str]:
    """Return validation errors for a parsed scenario."""

    if not isinstance(scenario, dict):
        return ["scenario: top-level value must be an object"]

    errors: list[str] = []
    for field in (
        "schema_version",
        "id",
        "title",
        "summary",
        "scope",
        "initial_conditions",
    ):
        _require_string(scenario, field, errors)

    if scenario.get("schema_version") != "1.0":
        errors.append("schema_version: must equal '1.0'")

    severity = scenario.get("severity")
    allowed_severities = ("low", "moderate", "high", "critical")
    if severity not in allowed_severities:
        errors.append(
            "severity: must be one of " + ", ".join(allowed_severities)
        )

    duration = scenario.get("estimated_duration_minutes")
    if (
        not isinstance(duration, int)
        or isinstance(duration, bool)
        or not 15 <= duration <= 480
    ):
        errors.append("estimated_duration_minutes: must be an integer from 15 to 480")

    for field in ("objectives", "participants", "facilitator_preparation", "success_criteria"):
        _require_string_list(scenario, field, errors)
    _require_string_list(scenario, "references", errors, nonempty=False)
    _validate_timeline(scenario.get("timeline"), errors)
    _validate_decision_points(scenario.get("decision_points"), errors)
    return errors


def _object_without_duplicate_keys(
    pairs: list[tuple[str, Any]],
) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValidationError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def load_scenario(path: str | Path) -> dict[str, Any]:
    """Load and validate a JSON scenario from *path*."""

    scenario_path = Path(path)
    try:
        with scenario_path.open("r", encoding="utf-8") as stream:
            scenario = json.load(stream, object_pairs_hook=_object_without_duplicate_keys)
    except FileNotFoundError as exc:
        raise ValidationError(f"{scenario_path}: file not found") from exc
    except PermissionError as exc:
        raise ValidationError(f"{scenario_path}: permission denied") from exc
    except json.JSONDecodeError as exc:
        raise ValidationError(
            f"{scenario_path}: invalid JSON at line {exc.lineno}, column {exc.colno}: "
            f"{exc.msg}"
        ) from exc

    errors = validate_scenario(scenario)
    if errors:
        formatted = "\n".join(f"- {error}" for error in errors)
        raise ValidationError(f"{scenario_path} is invalid:\n{formatted}")
    return scenario


def _bullets(items: list[str], prefix: str = "- ") -> str:
    return "\n".join(f"{prefix}{item}" for item in items)


def generate_packet(scenario: dict[str, Any]) -> str:
    """Generate a facilitator-ready Markdown packet from a validated scenario."""

    errors = validate_scenario(scenario)
    if errors:
        raise ValidationError("cannot generate packet:\n" + "\n".join(errors))

    timeline_lines: list[str] = []
    for inject in scenario["timeline"]:
        timeline_lines.extend(
            [
                f"### Minute {inject['minute']} — Inject",
                "",
                inject["inject"],
                "",
                "**Evidence available**",
                "",
                _bullets(inject.get("evidence") or ["None."]) or "- None.",
                "",
                "**Expected discussion**",
                "",
                inject["expected_discussion"],
                "",
            ]
        )

    decision_lines: list[str] = []
    for point in scenario["decision_points"]:
        decision_lines.extend(
            [
                f"### {point['title']}",
                "",
                point["prompt"],
                "",
                "**Possible choices**",
                "",
                _bullets(point["choices"]),
                "",
                f"**Facilitator notes:** {point['facilitator_notes']}",
                "",
            ]
        )

    return "\n".join(
        [
            f"# {scenario['title']}",
            "",
            "> Exercise packet for a fictional organization. Do not introduce real names, "
            "credentials, sensitive details, or production systems.",
            "",
            "## Exercise overview",
            "",
            f"- **Scenario ID:** `{scenario['id']}`",
            "- **Schema version:** " + scenario["schema_version"],
            f"- **Starting severity:** {scenario['severity'].title()}",
            f"- **Estimated duration:** {scenario['estimated_duration_minutes']} minutes",
            f"- **Scope:** {scenario['scope']}",
            "",
            scenario["summary"],
            "",
            "## Objectives",
            "",
            _bullets(scenario["objectives"]),
            "",
            "## Participants",
            "",
            _bullets(scenario["participants"]),
            "",
            "## Facilitator preparation",
            "",
            _bullets(scenario["facilitator_preparation"]),
            "",
            "## Rules of engagement",
            "",
            "- This is a discussion exercise; no participant should operate a real system.",
            "- State assumptions aloud and record unresolved questions.",
            "- The facilitator may pause, clarify, or advance an inject.",
            "- Use only synthetic artifacts supplied by this packet.",
            "- Record decisions, owners, and target times in the timeline worksheet.",
            "",
            "## Initial conditions",
            "",
            scenario["initial_conditions"],
            "",
            "## Inject timeline",
            "",
            *timeline_lines,
            "## Decision points",
            "",
            *decision_lines,
            "## Exercise success criteria",
            "",
            _bullets(scenario["success_criteria"]),
            "",
            "## Severity and timeline worksheet",
            "",
            "| Clock time | Exercise minute | Event or observation | Severity | Owner | "
            "Decision / action | Next check |",
            "|---|---:|---|---|---|---|---|",
            "|  |  |  |  |  |  |  |",
            "|  |  |  |  |  |  |  |",
            "|  |  |  |  |  |  |  |",
            "",
            "## Hotwash prompts",
            "",
            "- What happened, and when did the team recognize it?",
            "- Which decisions reduced or increased impact?",
            "- Where did roles, authority, or communication become unclear?",
            "- Which action has an owner and a due date?",
            "",
            "## References and safety notes",
            "",
            _bullets(scenario["references"]) or "- No external references required.",
            "",
            "---",
            "",
            "Generated locally with `ir-tabletop`.",
            "",
        ]
    )
