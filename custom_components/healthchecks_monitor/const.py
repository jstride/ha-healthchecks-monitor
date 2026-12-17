"""Healthchecks.io Monitor constants."""

from homeassistant.const import Platform

DOMAIN = "healthchecks_monitor"
DEFAULT_NAME = "Healthchecks.io Monitor"
SITE = "https://healthchecks.io"
PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR]
STATUSES = ("up", "grace", "down", "paused", "new")
