"""Healthchecks.io Monitor constants."""

from homeassistant.const import Platform

DOMAIN = "healthchecks_monitor"
SITE = "https://healthchecks.io"
PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR]
STATUSES = ("up", "grace", "down", "paused", "new")
