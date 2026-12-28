# Incident Response Tabletop Kit

A local-only documentation and tooling kit for running synthetic
incident-response tabletop exercises. The scenarios use fictional organizations,
generic technologies, and invented artifacts; they contain no employer-specific
details or private data.

## Contents

- `scenarios/` — validated JSON exercise scenarios
- `templates/` — facilitator, after-action, scenario-authoring, and worksheet
  templates
- `ir_tabletop/` — standard-library-only validation and packet-generation helper
- `tests/` — `unittest` coverage for validation, generation, and CLI behavior

## Quick start

Run with Python 3.10 or newer. No third-party packages are required.

Validate all sample scenarios:

```console
python -m ir_tabletop validate scenarios
```

Generate an exercise packet:

```console
python -m ir_tabletop generate scenarios/credential-exposure.json -o packets/credential-exposure.md
```

`packets/` is intentionally ignored. The generator creates the output
directory when needed.

Run tests:

```console
python -m unittest discover -s tests -v
```

Optionally install the local package and use the `ir-tabletop` console command:

```console
python -m pip install --no-deps -e .
ir-tabletop validate scenarios
```

## Exercise workflow

1. Copy `templates/scenario-template.json` and replace every fictional placeholder.
2. Validate the scenario with `python -m ir_tabletop validate PATH`.
3. Generate a packet and review it for accidental sensitive data.
4. Use `templates/facilitator-guide.md` while preparing and running the exercise.
5. Record events and severity changes with
   `templates/severity-timeline-worksheet.md`.
6. Capture follow-up work in `templates/after-action-template.md`.
7. Keep evidence and recordings out of the repository unless they are fully
   synthetic and approved for inclusion.

## Scenario format

Scenario files are UTF-8 JSON and use schema version `1.0`. Required fields
include metadata, objectives, participants, preparation notes, an ordered
timeline of injects, decision points, and measurable success criteria. The
validator rejects missing fields, invalid values, non-positive timeline
ordering, and duplicate JSON keys.

## Safety and facilitation

Tabletops are discussion-only exercises. Never connect an exercise helper to
production, use real credentials, include actual personal information, or ask
participants to execute a potentially disruptive action. A facilitator should
set a stop condition and distinguish observed facts from assumptions.

## License

This project is available under the MIT License. See `LICENSE`.
