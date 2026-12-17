"""Healthchecks.io Monitor."""

from datetime import timedelta

from homeassistant.helpers.event import async_track_time_interval

from .const import PLATFORMS
from .coordinator import MonitorCoordinator


async def async_setup_entry(hass, entry):
    """Start project monitoring and optionally report Home Assistant uptime."""
    entry.runtime_data = coordinator = MonitorCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    if entry.data.get("ping_url"):
        entry.async_on_unload(
            async_track_time_interval(hass, coordinator.heartbeat, timedelta(minutes=5))
        )
        await coordinator.heartbeat(None)
    return True


async def async_unload_entry(hass, entry):
    """Unload the project."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
