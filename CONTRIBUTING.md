# Contributing to Home Assistant IR Manager

Thank you for helping improve the project. The integration deliberately sends
commands through an existing Tuya Local remote; it does not guess device support
or automatically retry an uncertain IR power command.

## Development setup

Use Python 3.13 and Node.js 22 (22.13 or later for ESLint 10). The runtime
integration has no new development-tool dependencies.

```sh
python -m venv .venv
# macOS/Linux:
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
npm ci --ignore-scripts
```

Run these checks before opening a pull request:

```sh
ruff check .
ruff format --check .
python -m unittest discover -s tests -v
python -m compileall -q custom_components
npm run lint
npm run format:check
npm test
```

To correct safe lint violations and format Python/JavaScript:

```sh
ruff check --fix .
ruff format .
npm run format
```

The checks in GitHub Actions apply the same tools and commands. Ruff is scoped
to Python source; npm scripts explicitly target the frontend card and its test.
Never run a bulk formatter across the IR profile/catalog JSON, translations,
or generated data.

## Where to make changes

| Path (inside `custom_components/daikin_ir_manager/`) | Responsibility |
| --- | --- |
| `__init__.py` | Integration lifecycle, services and Lovelace resource registration |
| `const.py` | Stable domain, version and profile constants |
| `config_flow.py` | Setup and options, profile selection, temperature limits |
| `discovery.py` | Entity/device registry discovery and same-device sensors |
| `climate.py` | Home Assistant climate entity, persistence, services and timer lifecycle |
| `engine.py` | Home Assistant-independent IR command validation and serialized state transitions |
| `daikin64_timer.py` | DAIKIN64 timer frame encoding for the supported profile |
| `frontend/remote-card.js` | Lovelace remote and manager cards |
| `profiles/` | Data and captured IR commands; preserve original identifiers and payloads |

The `tests/` directory contains deterministic state-machine, profile, discovery
and frontend tests; `tools/` contains maintenance, documentation and packaging
scripts. The supported Home Assistant setup is described in [SETUP.md](SETUP.md).

## Integration smoke test

The smoke test runs against actual Home Assistant 2026.11.0 using Python 3.14,
a temporary configuration, and a fake remote. It never uses a real home's ACs.

```sh
python3.14 -m venv .ha-venv
source .ha-venv/bin/activate
python -m pip install homeassistant==2026.11.0
python tests/ha_smoke.py
```

## Review checklist

- Keep UI labels separate from exact profile command keys.
- Preserve existing entity IDs, storage IDs, domain, service names and resource URLs.
- Validate mode, fan, temperature, power behavior, timers and error handling.
- Keep captured IR payloads byte-identical unless intentionally fixing a separately
  reviewed, documented profile issue supported by evidence.
- Separate formatting-only improvements from functional changes or release changes.
- A passing mock-remote test establishes software behavior; physical device
  compatibility still needs an authorized hardware test.
