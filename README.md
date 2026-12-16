# Antarc FpControler for Home Assistant

[![Tests](https://github.com/EmmanuelP/antarc-fpcontroler/actions/workflows/tests.yml/badge.svg)](https://github.com/EmmanuelP/antarc-fpcontroler/actions/workflows/tests.yml)

Custom integration for [Antarc](https://www.antarc.fr) **FpControler.4/8** "fil pilote"
controllers over Modbus/TCP.

## Features
- One **select** per output: Comfort, Comfort -1 °C, Comfort -2 °C, Eco,
  Frost protection, Off (fil-pilote standard).
- Optional **dual-heater switches**. If one fil-pilote wire drives two heaters through
  diodes of opposite direction, enable the channel under *Configure → Dual-heater
  channels* to get two on/off switches, *heater A* and *heater B*:

  | Heater A | Heater B | Mode written |
  |----------|----------|--------------|
  | on       | on       | Comfort      |
  | on       | off      | Frost protection |
  | off      | on       | Off          |
  | off      | off      | Eco          |

  **Wiring note:** a heater whose phase and neutral are swapped reads *Frost
  protection* and *Off* the other way round (FpControler manual, section 6.5).
  On a dual-heater channel this swaps heater A and heater B: either rename the two
  switches, or swap phase and neutral on that heater. If *all* heaters on a
  controller behave that way, swap phase and neutral on the FpControler instead.
  Comfort -1 °C and Comfort -2 °C are sent on a 5-minute cycle, so heaters can take
  up to 5 minutes to react to them.

## Installation
### HACS
Add this repository as a custom repository (type *Integration*) in HACS, install
**Antarc FpControler**, then restart Home Assistant.
### Manual
Copy `custom_components/antarc_fpcontroler` into your `config/custom_components/`
directory and restart Home Assistant.

## Configuration
*Settings → Devices & services → Add integration → Antarc FpControler*, then enter:
- **Host** and **Port** (502)
- **Model**: 4 or 8 outputs
- **Name** (optional, defaults to the host)

Add one entry per controller. Under **Configure** you can set the polling interval
(30 s by default) and the dual-heater channels.

### Changing the host or replacing a controller
*Settings → Devices & services → Antarc FpControler → ⋮ → Reconfigure* lets you change
the host, port or model. You can also point the entry to a replacement controller,
even though it has another serial number. The entities keep their IDs, names, areas
and history. If the new model has fewer outputs, the extra channels are removed.

### Migrating from YAML
For each `modbus:` hub, add one entry with the same host. Switch `address: 20 + n`
becomes channel `n + 1`. For the template switches, enable that channel as dual
heater: `_a` maps to *heater A* and `_b` to *heater B*. Rename the entities in the UI
(you can reuse the old entity IDs), then remove the YAML and restart.

## Removal
*Settings → Devices & services → Antarc FpControler → ⋮ → Delete*, then remove the
integration from HACS or delete the `custom_components/antarc_fpcontroler` directory.

## Development
```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements_test.txt
.venv/bin/ruff check . && .venv/bin/ruff format --check .
.venv/bin/python -m pytest
```
