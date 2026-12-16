# Decision log

## 2026-11-25 — Modbus access through pymodbus, not the core modbus integration
- Decided: each config entry owns an `AsyncModbusTcpClient` (pymodbus), pinned to the
  same version as HA's core `modbus` integration (`pymodbus==3.13.1`).
- Why: the core modbus integration is YAML-only and cannot be configured from a config
  entry; the goal is to drop YAML entirely.
- Rejected: requiring a YAML modbus hub and calling `modbus.write_register`.

## 2026-11-25 — One `select` entity per channel for the regular fil-pilote mode
- Decided: options comfort, comfort_1, comfort_2, eco, frost_protection, off, mapped to
  register values 5, 4, 3, 2, 1, 0 (FPControler mapping FW22.00+, regs 20–27).
- Rejected: `climate` entity (no temperature, awkward hvac_mode/preset fit).

## 2026-11-25 — Dual-heater (diode hack) switches are additive
- Decided: channels listed in the `dual_channels` option get two extra switches,
  heater A and heater B; the select stays available. Stale switches are removed
  from the entity registry when a channel leaves the list.
- Truth table (same as the old template switches): 5 → A on/B on, 1 → A on/B off,
  0 → A off/B on, 2 → both off; 3/4 read as both on. A switch reads a fresh register
  value before writing so the other heater's state is kept.
- Rejected: replacing the select by the switches on dual channels.

## 2026-11-25 — Configuration surface
- Decided: config flow asks host, port, Modbus address, model (4 or 8 channels) and an
  optional name; options flow holds polling interval (default 30 s) and dual channels.
  No per-channel names: entities are renamed in the HA UI.
- Unique ID: controller serial number (reg 17), falling back to `host:port:slave`.
- Out of scope for v1: watchdog, default modes, "FP All", temperature, reset registers.

## 2026-11-25 — No Modbus address field (supersedes part of "Configuration surface")
- Decided: the config flow no longer asks for the Modbus address; it is fixed to 20
  (`MODBUS_SLAVE`). The fallback unique ID becomes `host:port`.
- Why: the manual (section 8.3) states the slave address of TCP models is 20, not
  modifiable and mandatory; the field could only cause misconfiguration.
- Rejected: keeping it as an advanced field. RTU models or Modbus gateways would
  need it back.

## 2026-11-27 — Integration icon shipped in `brand/`
- Decided: the Antarc symbol (gear in a gradient rhombus, no text), supplied by the
  user as `icon.png` (256 px) and `icon@2x.png` (512 px), lives in
  `custom_components/antarc_fpcontroler/brand/`, which HA serves for custom
  integrations.
- Rejected: a pull request to home-assistant/brands, and cropping the logo from the
  PDF or website, both too low resolution (about 140 px).

## 2026-11-27 — Controller photo as integration icon (supersedes "Integration icon")
- Decided: `brand/icon.png` / `icon@2x.png` show a photo of the FpControler (supplied
  by the user) on a transparent background, trimmed and centred, instead of the
  Antarc symbol.
- Why: avoid using the manufacturer's mark as the integration's icon.
- Rejected: the Antarc symbol; the first photo version (white background and a
  leftover "Suivant" tooltip).

## 2026-11-27 — Minimal CI: one GitHub Actions job with uv
- Decided: `.github/workflows/tests.yml` runs ruff and pytest on Python 3.14 only, on
  pushes to `main` and on pull requests, skipping docs/Markdown-only changes and
  cancelling superseded runs. uv installs the packages, with its cache keyed on
  `requirements_test.txt`, which is pinned to exact versions.
- Why: the Home Assistant test environment is large; pins plus the uv cache keep each
  run short and reproducible. HA 2026.10 needs Python >= 3.14.2, so `pyproject.toml`
  now says `>=3.14`.
- Rejected: a Python version matrix, coverage upload, and pip with `actions/setup-python`
  (slower installs). Unpinned test deps were rejected too: they can break CI
  unexpectedly and defeat the cache.

## 2026-12-16 — An empty hub title falls back to the host
- Decided: when the config entry title is empty (the user cleared the hub name), the
  integration sets it back to the host, as the config flow does on first setup. The
  device name follows the title. Done at setup and through the
  `SIGNAL_CONFIG_ENTRY_CHANGED` dispatcher signal.
- Why: HA otherwise shows the integration name ("Antarc FpControler"), which is
  inconsistent with the first configuration and ambiguous with several controllers.
- Rejected: an entry update listener (HA refuses it with `OptionsFlowWithReload`), and
  keeping HA's integration-name fallback.

## 2026-12-16 — Mode icons through icon translations
- Decided: `icons.json` gives each fil-pilote mode of the `fp_mode` select a state icon
  (radiator, thermometer down/minus, leaf, snowflake-thermometer, radiator-off), and
  the heater switches a radiator / radiator-off icon. The frontend uses them for the
  entity icon and for per-option icons where a card shows them (Tile "select options").
- Rejected: `_attr_icon` or an `icon` property in Python, which HA discourages and which
  bypasses icon translations.

## 2026-12-16 — Reconfigure flow that can replace the controller
- Decided: a `reconfigure` step changes host, port and model. It accepts a controller
  with another serial: the entry unique ID, the entity unique IDs (serial prefix) and the
  device identifier are migrated, so entity IDs, names, areas and history are kept. A
  serial already used by another entry aborts with `already_configured`. The title
  follows the host unless the user named the entry. With a smaller model, the selects
  and dual-heater channels above the new count are removed.
- Why: swapping a faulty unit should not force delete + re-add, which loses entities.
- Rejected: aborting on a serial mismatch (HA's usual reconfigure rule), and switching
  entity unique IDs to the entry ID (needs a registry migration for every install and
  gives up serial-based duplicate detection).

## 2026-12-16 — Gold quality scale: diagnostics and exemptions
- Decided: add config entry diagnostics with entry data/options, controller info and
  the raw registers. Host, serial, unique ID and title are redacted, since the title
  defaults to the host. The README gets the Gold documentation sections. Discovery is
  exempt because the controller has no mDNS/SSDP and its MAC prefix is unknown.
  dynamic/stale devices, entity category/device class/disabled-by-default and repair
  issues are exempt too.
- Rejected: syrupy snapshots for the diagnostics test (a plain dict is enough for one
  small payload), and a DHCP matcher on a guessed MAC prefix.
