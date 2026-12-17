"""Automation-friendly problem indicators."""

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)

from .entity import CheckEntity, discover


async def async_setup_entry(hass, entry, async_add_entities):
    """Set up problem sensors."""
    discover(entry, async_add_entities, Problem)


class Problem(CheckEntity, BinarySensorEntity):
    """Flag late or failed checks, leaving inactive checks indeterminate."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    @property
    def name(self):
        return f"{super().name} problem"

    @property
    def is_on(self):
        return {"up": False, "grace": True, "down": True}.get(self.check.get("status"))
