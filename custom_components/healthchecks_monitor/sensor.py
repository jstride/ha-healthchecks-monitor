"""Show all API states and a project overview."""

from collections import Counter

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity

from .const import STATUSES
from .entity import CheckEntity, ProjectEntity, discover


async def async_setup_entry(hass, entry, async_add_entities):
    """Set up status sensors."""
    async_add_entities([Summary(entry.runtime_data, "summary")])
    discover(entry, async_add_entities, Status)


class Status(CheckEntity, SensorEntity):
    """Exact v3 state plus timing and schedule metadata."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = STATUSES
    _attr_translation_key = "check_status"

    @property
    def native_value(self):
        return self.check.get("status")

    @property
    def extra_state_attributes(self):
        return {k: v for k, v in self.check.items() if k not in ("name", "status")}

    @property
    def icon(self):
        return {
            "up": "mdi:check-circle",
            "grace": "mdi:clock-alert",
            "down": "mdi:alert-circle",
            "paused": "mdi:pause-circle",
            "new": "mdi:clock-outline",
        }.get(self.native_value, "mdi:help-circle")


class Summary(ProjectEntity, SensorEntity):
    """Count checks needing attention without treating paused checks as failures."""

    _attr_name = "Checks needing attention"
    _attr_icon = "mdi:clipboard-alert-outline"

    @property
    def native_value(self):
        return sum(
            c["status"] in ("grace", "down") for c in self.coordinator.data.values()
        )

    @property
    def extra_state_attributes(self):
        counts = Counter(c["status"] for c in self.coordinator.data.values())
        return {
            "total": len(self.coordinator.data),
            "unknown": counts[None],
            **{status: counts[status] for status in STATUSES},
        }
