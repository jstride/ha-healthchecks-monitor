"""Set up independent Healthchecks projects."""

from hashlib import sha256

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)
from homeassistant.helpers.update_coordinator import UpdateFailed
from yarl import URL

from .const import DEFAULT_NAME, DOMAIN, SITE
from .coordinator import InvalidKeyError, fetch_checks

SECRET = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))


SCHEMA = vol.Schema(
    {
        vol.Required("name", default=DEFAULT_NAME): str,
        vol.Required("api_key"): SECRET,
        vol.Required("site_root", default=SITE): str,
        vol.Optional("ping_url"): SECRET,
    }
)


def validate_url(value):
    """Require absolute server URLs without embedded credentials."""
    url = URL(value)
    if (
        url.scheme not in {"http", "https"}
        or not url.host
        or url.user is not None
        or url.query_string
        or url.fragment
    ):
        raise ValueError
    return value


class MonitorFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Configure monitoring without sending a test heartbeat."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            data = {k: v.strip() for k, v in user_input.items() if v and v.strip()}
            try:
                data["site_root"] = validate_url(data["site_root"].rstrip("/"))
                if "ping_url" in data:
                    validate_url(data["ping_url"])
                if not data.get("name") or not data.get("api_key"):
                    return self.async_show_form(
                        step_id="user",
                        data_schema=SCHEMA,
                        errors={"base": "invalid_input"},
                    )
                await fetch_checks(async_get_clientsession(self.hass), data)
            except (ValueError, KeyError):
                errors["base"] = "invalid_input"
            except InvalidKeyError:
                errors["base"] = "invalid_auth"
            except UpdateFailed:
                errors["base"] = "cannot_connect"
            else:
                identity = data["site_root"] + "|" + data["api_key"]
                await self.async_set_unique_id(sha256(identity.encode()).hexdigest())
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=data["name"], data=data)
        return self.async_show_form(step_id="user", data_schema=SCHEMA, errors=errors)
