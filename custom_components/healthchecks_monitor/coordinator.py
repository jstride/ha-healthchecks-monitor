"""Read a project in a single request without storing ping credentials in states."""

from datetime import timedelta
from hashlib import sha256
from http import HTTPStatus
from logging import getLogger

from aiohttp import ClientError, ClientTimeout
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN, STATUSES

LOGGER = getLogger(__name__)
FIELDS = (
    "name",
    "slug",
    "tags",
    "started",
    "last_ping",
    "next_ping",
    "grace",
    "timeout",
    "schedule",
    "tz",
    "n_pings",
    "last_duration",
)


class InvalidKeyError(Exception):
    """The server rejected the project key."""


def parse_checks(payload):
    """Normalise both read-only and full access responses, failing closed."""
    if not isinstance(payload, dict) or not isinstance(payload.get("checks"), list):
        msg = "Invalid checks response"
        raise UpdateFailed(msg)
    result = {}
    for raw in payload["checks"]:
        if not isinstance(raw, dict):
            msg = "Malformed check"
            raise UpdateFailed(msg)
        key = raw.get("unique_key") or raw.get("uuid")
        if not isinstance(key, str) or not key.strip():
            msg = "Missing check identifier"
            raise UpdateFailed(msg)
        uid = sha256(key.encode()).hexdigest()
        if uid in result:
            msg = "Duplicate check identifier"
            raise UpdateFailed(msg)
        status = raw.get("status")
        result[uid] = {field: raw[field] for field in FIELDS if field in raw}
        result[uid]["status"] = status if status in STATUSES else None
    return result


async def fetch_checks(session, data):
    """Read checks without following redirects with the API key."""
    try:
        async with session.get(
            data["site_root"] + "/api/v3/checks/",
            headers={"X-Api-Key": data["api_key"]},
            timeout=ClientTimeout(total=15),
            allow_redirects=False,
        ) as response:
            if response.status in (HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN):
                raise InvalidKeyError
            if response.status != HTTPStatus.OK:
                msg = f"Healthchecks returned HTTP {response.status}"
                raise UpdateFailed(msg)
            return parse_checks(await response.json())
    except (ClientError, TimeoutError, ValueError):
        msg = "Cannot read Healthchecks API"
        raise UpdateFailed(msg) from None


class MonitorCoordinator(DataUpdateCoordinator):
    """Poll independently of the optional Home Assistant heartbeat."""

    def __init__(self, hass, entry):
        super().__init__(
            hass,
            LOGGER,
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(minutes=1),
            always_update=False,
        )
        self.session = async_get_clientsession(hass)

    async def _async_update_data(self):
        try:
            return await fetch_checks(self.session, self.config_entry.data)
        except InvalidKeyError:
            msg = "Healthchecks rejected the API key"
            raise UpdateFailed(msg) from None

    async def heartbeat(self, _now):
        """Send only to the configured ping URL, never including the project key."""
        try:
            async with self.session.get(
                self.config_entry.data["ping_url"],
                timeout=ClientTimeout(total=10),
                allow_redirects=False,
            ) as response:
                if response.status == HTTPStatus.OK:
                    return
        except (ClientError, TimeoutError, ValueError):
            pass
        LOGGER.warning(
            "Home Assistant heartbeat failed for %s", self.config_entry.title
        )
