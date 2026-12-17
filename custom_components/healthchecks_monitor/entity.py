"""Entity lifecycle for projects whose check list changes while running."""

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DEFAULT_NAME, DOMAIN


def discover(entry, add_entities, entity_type):
    """Add new checks once and keep removed checks unavailable until they return."""
    coordinator = entry.runtime_data
    known = set()

    @callback
    def add_new():
        if not coordinator.last_update_success:
            return
        new = [uid for uid in coordinator.data if uid not in known]
        if new:
            known.update(new)
            add_entities([entity_type(coordinator, uid) for uid in new])

    entry.async_on_unload(coordinator.async_add_listener(add_new))
    add_new()


class ProjectEntity(CoordinatorEntity):
    """Group sensors by project."""

    def __init__(self, coordinator, uid):
        super().__init__(coordinator)
        entry = coordinator.config_entry
        # Only prepend a project name when it distinguishes the project.
        self._attr_has_entity_name = entry.title != DEFAULT_NAME
        self._attr_unique_id = f"{entry.entry_id}_{uid}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Healthchecks.io",
        )


class CheckEntity(ProjectEntity):
    """A stable check identity independent of its display name."""

    def __init__(self, coordinator, uid):
        super().__init__(coordinator, uid)
        self.uid = uid
        self._original_name = (
            self.check.get("name") or self.check.get("slug") or f"Check {uid[:8]}"
        )

    @property
    def check(self):
        return self.coordinator.data.get(self.uid, {})

    @property
    def available(self):
        return super().available and self.uid in self.coordinator.data

    @property
    def name(self):
        return self.check.get("name") or self.check.get("slug") or self._original_name
