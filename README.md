# Healthchecks.io Monitor

A custom Home Assistant integration for [Healthchecks Management API v3](https://healthchecks.io/docs/api/). One request per project per minute. Late checks appear as warnings even before their grace period expires.

## Installation

1. In HACS, open the menu, choose **Custom repositories**, and add `https://github.com/jstride/ha-healthchecks-monitor` as **Integration**. Download it and restart Home Assistant. For a manual install, copy `custom_components/healthchecks_monitor` to the same location under your Home Assistant configuration directory and restart.
2. In **Settings → Devices & services → Add integration**, search for **Healthchecks.io Monitor**.
3. Give the project a distinct name and enter its read-only project API key from Healthchecks project settings. Full-access keys also work. Use the default site URL for the hosted service or your own v3 site root, including any path prefix. Use HTTPS. Plain HTTP exposes credentials in transit.
4. Optionally paste the full ping URL of a dedicated Home Assistant check. This reports success on setup and every five minutes independently of monitoring. Leave it blank for monitoring only. Allow for polling jitter when setting the check's grace period.
5. Repeat for additional projects. Use one key per project. Different keys for the same project will create independent entries.

## What appears in Home Assistant

The default project shows short names such as **Calendar / Work**. A custom project title stays in the friendly name to distinguish checks across projects. Existing entity IDs and user overrides are preserved.

For traffic light dashboards, colour the status sensor icon green for `up`, amber for `grace`, red for `down` and grey otherwise. The binary problem sensor combines late and down into a single alert.

| Status sensor state | Display | Problem binary sensor |
| --- | --- | --- |
| `up` | Healthy | off |
| `grace` | Late | on |
| `down` | Down | on |
| `paused` | Paused | unknown |
| `new` | New | unknown |

Use the status sensor for transitions such as `grace` to `down`, since the problem sensor stays on throughout. Unknown API states produce unknown readings. A failed refresh or a removed check makes the affected sensors unavailable. New checks appear automatically. Removed entities are retained for history and can be removed manually after confirming the check was retired.

**Checks needing attention** counts late and down checks. Its attributes include the total and counts by status. Check attributes include last and next ping, grace in seconds, tags, schedule and running state when supplied. Last ping is the latest reported ping and can include a failure. A short transition between polls may be missed.

## Switching from the original integration

This is a separate domain (`healthchecks_monitor`). Existing dashboards and automations keep using the original entities until you change their references. Add the new integration without a heartbeat first, compare readings, then move automations over. The new problem sensor is **on when something is wrong**, the opposite of the old connectivity sensor. Avoid sending two heartbeats to the same check. No keys or settings are imported automatically.

## Development

Use Python 3.13 and install `requirements.txt` in a virtual environment. Run `python -m unittest discover -s tests -v`, `ruff check .` and `ruff format --check .`. Tests use simulated API responses and do not contact your project.

Forked from [custom-components/healthchecksio](https://github.com/custom-components/healthchecksio). See [MIT licence](LICENSE).
