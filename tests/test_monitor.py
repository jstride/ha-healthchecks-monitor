"""Exercise the monitor with Home Assistant entities and simulated API replies."""

from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, MagicMock

from homeassistant.helpers.update_coordinator import UpdateFailed

from custom_components.healthchecks_monitor.binary_sensor import Problem
from custom_components.healthchecks_monitor.config_flow import SCHEMA
from custom_components.healthchecks_monitor.coordinator import (
    InvalidKeyError,
    fetch_checks,
    parse_checks,
)
from custom_components.healthchecks_monitor.entity import discover
from custom_components.healthchecks_monitor.sensor import Status, Summary


class MonitorTests(IsolatedAsyncioTestCase):
    """Verify warning semantics and safe behaviour when data is missing."""

    def setUp(self):
        self.coordinator = MagicMock(last_update_success=True)
        self.coordinator.config_entry.entry_id = "project"
        self.coordinator.config_entry.title = "Home"
        self.coordinator.data = parse_checks(
            {"checks": [{"unique_key": "stable", "name": "Work", "status": "up"}]}
        )
        self.uid = next(iter(self.coordinator.data))

    async def test_default_project_names(self):
        original = Status(self.coordinator, self.uid)
        self.assertTrue(original.has_entity_name)
        self.coordinator.config_entry.title = SCHEMA({"api_key": "example"})["name"]
        status = Status(self.coordinator, self.uid)
        self.assertEqual(original.unique_id, status.unique_id)
        self.assertEqual(
            original.device_info["identifiers"], status.device_info["identifiers"]
        )
        for entity, name in (
            (status, "Work"),
            (Problem(self.coordinator, self.uid), "Work problem"),
            (Summary(self.coordinator, "summary"), "Checks needing attention"),
        ):
            self.assertFalse(entity.has_entity_name)
            self.assertEqual(entity.name, name)

    async def test_states(self):
        status = Status(self.coordinator, self.uid)
        problem = Problem(self.coordinator, self.uid)
        for state, expected in (
            ("grace", True),
            ("down", True),
            ("up", False),
            ("paused", None),
            ("new", None),
            ("unexpected", None),
        ):
            self.coordinator.data = parse_checks(
                {"checks": [{"unique_key": "stable", "status": state}]}
            )
            self.assertEqual(
                status.native_value, None if state == "unexpected" else state
            )
            self.assertIs(problem.is_on, expected)
        self.coordinator.data = {}
        self.assertFalse(status.available)
        self.assertFalse(problem.available)
        self.assertIsNone(problem.is_on)

    async def test_discovery_and_totals(self):
        entry = self.coordinator.config_entry
        entry.runtime_data = self.coordinator
        entities = []
        discover(entry, entities.extend, Status)
        refresh = self.coordinator.async_add_listener.call_args.args[0]
        self.coordinator.data.update(
            parse_checks(
                {
                    "checks": [
                        {"uuid": state, "status": state}
                        for state in ("grace", "down", "paused")
                    ]
                }
            )
        )
        refresh()
        refresh()
        self.assertEqual(len(entities), 4)
        summary = Summary(self.coordinator, "summary")
        self.assertEqual(summary.native_value, 2)
        self.assertEqual(summary.extra_state_attributes["paused"], 1)
        self.coordinator.last_update_success = False
        self.assertFalse(summary.available)
        self.assertFalse(entities[0].available)

    async def test_project_request(self):
        data = SCHEMA({"api_key": "example"})
        session = MagicMock()
        response = session.get.return_value.__aenter__.return_value
        response.status = 200
        response.json = AsyncMock(
            return_value={
                "checks": [
                    {
                        "uuid": "private-id",
                        "ping_url": "private-url",
                        "status": "grace",
                        "started": True,
                    }
                ]
            }
        )
        checks = await fetch_checks(session, data)
        self.assertNotIn("private", str(checks))
        self.assertTrue(next(iter(checks.values()))["started"])
        self.assertEqual(
            session.get.call_args.args[0], "https://healthchecks.io/api/v3/checks/"
        )
        self.assertFalse(session.get.call_args.kwargs["allow_redirects"])
        for code, error in (
            (401, InvalidKeyError),
            (403, InvalidKeyError),
            (429, UpdateFailed),
            (500, UpdateFailed),
        ):
            response.status = code
            with self.assertRaises(error):
                await fetch_checks(session, data)

    async def test_invalid_payload(self):
        for payload in (
            {},
            {"checks": [{}]},
            {"checks": None},
            {"checks": [{"uuid": "x"}] * 2},
        ):
            with self.assertRaises(UpdateFailed):
                parse_checks(payload)
