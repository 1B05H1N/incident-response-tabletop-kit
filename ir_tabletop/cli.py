"""Command-line interface for the tabletop helper."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core import ValidationError, generate_packet, load_scenario


def _scenario_paths(values: list[str], recursive: bool = False) -> list[Path]:
    paths: list[Path] = []
    for value in values:
        path = Path(value)
        if path.is_dir():
            pattern = "**/*.json" if recursive else "*.json"
            paths.extend(sorted(path.glob(pattern)))
        else:
            paths.append(path)
    return paths


def validate_command(args: argparse.Namespace) -> int:
    paths = _scenario_paths(args.paths, args.recursive)
    if not paths:
        print("No scenario files found.", file=sys.stderr)
        return 1

    failures = 0
    for path in paths:
        try:
            load_scenario(path)
        except ValidationError as exc:
            failures += 1
            print(exc, file=sys.stderr)
        else:
            print(f"OK: {path}")
    return 1 if failures else 0


def generate_command(args: argparse.Namespace) -> int:
    try:
        scenario = load_scenario(args.scenario)
        packet = generate_packet(scenario)
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(packet, encoding="utf-8")
    except (OSError, ValidationError) as exc:
        print(exc, file=sys.stderr)
        return 1
    print(f"Wrote {output}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ir-tabletop",
        description="Validate tabletop scenarios and generate local exercise packets.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate = subparsers.add_parser("validate", help="validate one or more JSON files")
    validate.add_argument("paths", nargs="+", help="scenario files or directories")
    validate.add_argument(
        "-r", "--recursive", action="store_true", help="find JSON files recursively"
    )
    validate.set_defaults(handler=validate_command)

    generate = subparsers.add_parser("generate", help="generate a Markdown packet")
    generate.add_argument("scenario", help="validated scenario JSON file")
    generate.add_argument("-o", "--output", required=True, help="output Markdown path")
    generate.set_defaults(handler=generate_command)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.handler(args)
