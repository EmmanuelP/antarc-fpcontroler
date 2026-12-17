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

  ![Dual-heater wiring: one fil-pilote output, two diodes of opposite direction](docs/dual-heater-diode.svg)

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

## Supported devices
- Antarc **FpControler.4** and **FpControler.8** with the Modbus/TCP interface.
- Firmware **22.00 or later** (register mapping FW22.00+). The firmware version is shown
  on the device page.

## Entities
For a controller named `fpctrl01`:
| Entity | Example ID | Purpose |
|---|---|---|
| Select | `select.fpctrl01_channel_3` | Fil-pilote mode of output 3 |
| Switch | `switch.fpctrl01_channel_1_heater_a` | Heater A of a dual-heater output |
| Switch | `switch.fpctrl01_channel_1_heater_b` | Heater B of a dual-heater output |

## Data updates
The controller is polled every 30 s by default, with all outputs read in one request.
The interval can be changed under *Configure*. A mode set from Home Assistant shows
up at once. A change made by another Modbus client shows up at the next poll. If the controller stops answering, its entities become
unavailable and recover on their own.

## Use cases and examples
- Comfort during the day and Eco at night, for each room:
  ```yaml
  automation:
    - alias: Bedroom heater to Eco at night
      triggers:
        - trigger: time
          at: "22:30:00"
      actions:
        - action: select.select_option
          target:
            entity_id: select.fpctrl01_channel_3
          data:
            option: eco
  ```
- Frost protection for the whole house when leaving for holidays: target several
  selects with option `frost_protection`.
- Two small heaters on one fil-pilote wire (dual-heater hack) driven as two on/off
  switches, e.g. from a thermostat (`generic_thermostat`) per heater.

## Known limitations
- Modbus/TCP only. RTU models and Modbus gateways are not supported (the slave
  address is fixed to 20).
- Not supported: the watchdog, default modes, "FP All", the temperature input and
  the reset registers.
- Comfort -1 °C and Comfort -2 °C are pulsed on a 5-minute cycle, so heaters react
  slowly to them. Dual-heater switches only use Comfort, Frost protection, Off and Eco.
- No automatic discovery: the host has to be entered by hand.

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

## Troubleshooting
- **Failed to connect**: check that the controller answers on the network (ping the
  host), that its IP configuration matches your network, and that nothing blocks
  TCP port 502. If an old YAML `modbus:` hub still polls the same controller, remove
  it.
- **Heater A and heater B are swapped**, or Frost protection and Off are inverted: see
  the wiring note under *Features*.
- **Controller replaced or host changed**: use *Reconfigure* (see above). There is no
  need to delete the entry.
- **Entities unavailable**: the controller stopped answering. Download the
  diagnostics (*⋮ → Download diagnostics*) and attach them to an issue. The host
  and serial number are redacted.

## Removal
*Settings → Devices & services → Antarc FpControler → ⋮ → Delete*, then remove the
integration from HACS or delete the `custom_components/antarc_fpcontroler` directory.

## Development
```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements_test.txt
.venv/bin/ruff check . && .venv/bin/ruff format --check .
.venv/bin/python -m pytest
```
