# Project: Home Assistant custom integration for Antarc FpControler (modbus/tcp)
- Domain: `antarc_fpcontroler`; Home Assitant market place compatible custom integration.
- Use a UI config flow only (no YAML). Use `DataUpdateCoordinator` for polling.
- Use the modbux integration
- Follow the Home Assistant developer docs and the quality scale (Bronze first).
- Include pytest tests
- Run ruff and pytest after each change
- Goal is to replace the manual configuration, like what is shown in
  docs/homeassistant-config.yaml
- A FpControler is a "fil pilote" controller
- The integration should provide a regular heating mode, respecting the "fil
  piloet" standard, as explained in the FpControler documentation
- The integration should provide 2 optional switches for a hack that allows to
  control 2 heaters with only one "fil pilote". An example of the configuration
for this hack is shown in the configuration file. It consists in adding a diode
between the "fil pilote" and the heater, with a different direction for each
heater
- Add an integration icon based on Antarc one
## Decision log
- Record every non-trivial design decision in `docs/decisions.md` before
  finishing a task: what was decided, why, and the alternatives rejected.
- Read `docs/decisions.md` at the start of a session and do not contradict an
  existing decision without asking the user; if a decision changes, add a new
  entry that supersedes the old one instead of deleting it.
- Keep entries short (a few lines), dated, and newest last.
- Do not record routine changes; use commit messages for those.
