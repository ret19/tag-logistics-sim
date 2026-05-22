# Tag Logistics Sim

Tag-driven logistics simulation engine — path planning, attrition, fleet scheduling, all controllable via JSON rules.

**Zero code extensions.** Add new terrain, fleet types, or cargo categories by writing JSON rules.

Originally developed as the simulation backend for a Godot-based game. Extracted and released as a standalone engine.

## Install

```bash
pip install networkx pydantic
```

## Quick start

```bash
# Run the demo
PYTHONPATH=. python demo.py

# CLI mode
PYTHONPATH=. python main.py --input my_scenario.json --output result.json

# Python API
PYTHONPATH=. python -c "
from src.core.simulator import run_simulation
import json
result = run_simulation({...})
print(json.dumps(result, indent=2))
"

# Web API
PYTHONPATH=. python web_interface/web_server.py
# → http://127.0.0.1:5000
```

## Documentation

| File | Content |
|------|---------|
| `demo.py` | Runnable minimal example |
| `JSON_GUIDE.md` | Full JSON format reference, rule syntax, scheduling modes |

## Core features

- **Tag-driven rule engine** — 3-tier evaluation: can it move? → how fast? → how much loss? All defined in JSON rules
- **Three scheduling modes** — Full auto / semi-auto (specify template)  / full manual (specify instance + path)
- **Deterministic** — Same input always produces same output
- **Extensible** — Pydantic models with `extra="allow"` accept arbitrary additional fields

## Project structure

```
├── src/
│   ├── algorithms/        # TagMatcher + Dijkstra + Attrition
│   ├── core/              # SimulationEngine + TaskProcessor + Inventory
│   ├── models/            # Pydantic data models + FleetManager
│   └── utils/             # File utilities
├── web_interface/         # Flask REST API (optional)
├── tests/
│   ├── regression/        # Bug-fix regression tests
│   ├── integration/       # End-to-end tests
│   └── unit/              # Unit tests
├── demo.py                # Runnable example
├── main.py                # CLI entry point
└── JSON_GUIDE.md          # JSON reference
```

## API endpoints (web mode)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/simulate` | POST | Run simulation |
| `/api/status` | GET | Server status |
| `/api/results` | GET | List results |
| `/api/results/<id>` | GET | Get specific result |

## Testing

```bash
# Run all tests with pytest (recommended)
pytest

# Or run individual test files
PYTHONPATH=. python tests/unit/test_basic.py
PYTHONPATH=. python tests/unit/minimal_test.py
PYTHONPATH=. python tests/integration/test_e2e.py
PYTHONPATH=. python tests/regression/test_bugfixes.py
PYTHONPATH=. python tests/regression/test_equivalence.py
```

## License

MIT
