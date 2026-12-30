"""Registry fixtures verify physical sensor binding, ambiguity and renames."""

import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


class Registry:
    def __init__(self, items):
        self.entities = {e.entity_id: e for e in items}

    def async_get(self, key):
        return self.entities.get(key) or next(
            (e for e in self.entities.values() if e.id == key), None
        )


def entity(entity_id, device='device1', kind=None, platform='tuya_local', disabled=None):
    return types.SimpleNamespace(
        entity_id=entity_id,
        id='registry-' + entity_id,
        domain=entity_id.split('.')[0],
        platform=platform,
        disabled_by=disabled,
        device_id=device,
        area_id=None,
        device_class=None,
        original_device_class=kind,
    )


class Discovery(unittest.TestCase):
    def setUp(self):
        self.remote = entity('remote.room1')
        self.temp = entity('sensor.room1_temp', kind='temperature')
        self.humidity = entity('sensor.room1_humidity', kind='humidity')
        self.items = [
            self.remote,
            self.temp,
            self.humidity,
            entity('sensor.room2_temp', 'device2', 'temperature'),
            entity('remote.cloud', platform='tuya'),
        ]
        self.registry = Registry(self.items)
        self.devices = types.SimpleNamespace(
            async_get=lambda _: types.SimpleNamespace(
                area_id='bedroom', name_by_user='IR device', name='IR'
            )
        )
        self.areas = types.SimpleNamespace(
            async_get_area=lambda _: types.SimpleNamespace(name='Bedroom')
        )
        self.hass = types.SimpleNamespace(states=types.SimpleNamespace(get=lambda _: None))
        helpers = types.ModuleType('homeassistant.helpers')
        helpers.entity_registry = types.SimpleNamespace(async_get=lambda _: self.registry)
        helpers.device_registry = types.SimpleNamespace(async_get=lambda _: self.devices)
        helpers.area_registry = types.SimpleNamespace(async_get=lambda _: self.areas)
        with patch.dict(
            sys.modules,
            {'homeassistant': types.ModuleType('homeassistant'), 'homeassistant.helpers': helpers},
        ):
            spec = importlib.util.spec_from_file_location(
                'discovery_fixture', ROOT / 'custom_components/daikin_ir_manager/discovery.py'
            )
            self.module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(self.module)

    def test_sensors_bind_only_to_same_physical_device(self):
        binding = self.module.describe(self.hass, self.remote.entity_id)
        self.assertEqual(binding['temperature'], self.temp.entity_id)
        self.assertEqual(binding['humidity'], self.humidity.entity_id)
        self.assertEqual(binding['name'], 'Bedroom AC')

    def test_only_unused_enabled_tuya_local_remotes(self):
        self.assertEqual(self.module.remote_ids(self.hass), ['remote.room1'])
        self.assertEqual(self.module.remote_ids(self.hass, [self.remote.id]), [])

    def test_ambiguous_sensors_are_rejected(self):
        other = entity('sensor.duplicate', kind='temperature')
        self.registry.entities[other.entity_id] = other
        with self.assertRaises(ValueError):
            self.module.describe(self.hass, self.remote.entity_id)

    def test_missing_sensor_is_not_invented(self):
        self.registry.entities.pop(self.temp.entity_id)
        self.assertIsNone(self.module.describe(self.hass, self.remote.entity_id)['temperature'])

    def test_binding_survives_entity_id_change(self):
        binding = self.module.describe(self.hass, self.remote.entity_id)
        self.registry.entities.pop(self.remote.entity_id)
        self.remote.entity_id = 'remote.renamed'
        self.registry.entities[self.remote.entity_id] = self.remote
        self.assertEqual(self.module.resolve(self.hass, binding, 'remote'), 'remote.renamed')
