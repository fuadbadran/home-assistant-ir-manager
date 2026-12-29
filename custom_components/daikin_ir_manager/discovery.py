"""Resolve only same-device sensors and Tuya Local remotes."""

from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er


def remote_ids(hass, exclude=()):
    return [
        e.entity_id
        for e in er.async_get(hass).entities.values()
        if e.domain == 'remote'
        and e.platform == 'tuya_local'
        and not e.disabled_by
        and e.id not in exclude
    ]


def describe(hass, remote):
    registry = er.async_get(hass)
    entry = registry.async_get(remote)
    if (
        entry is None
        or entry.platform != 'tuya_local'
        or entry.domain != 'remote'
        or entry.disabled_by
    ):
        raise ValueError('Select an enabled Tuya Local remote')
    device = dr.async_get(hass).async_get(entry.device_id) if entry.device_id else None
    area_id = entry.area_id or (device.area_id if device else None)
    area = ar.async_get(hass).async_get_area(area_id) if area_id else None
    state = hass.states.get(remote)
    name = (
        (area.name if area else None)
        or (device.name_by_user or device.name if device else None)
        or (state.name if state else remote)
    )
    result = {
        'remote': remote,
        'remote_registry_id': entry.id,
        'name': f'{name} AC',
        'area_id': area_id,
    }
    for kind in ('temperature', 'humidity'):
        candidates = []
        for sensor in registry.entities.values():
            if (
                not entry.device_id
                or sensor.device_id != entry.device_id
                or sensor.domain != 'sensor'
                or sensor.disabled_by
            ):
                continue
            value = hass.states.get(sensor.entity_id)
            device_class = (
                sensor.device_class
                or sensor.original_device_class
                or (value.attributes.get('device_class') if value else None)
            )
            if device_class == kind:
                candidates.append(sensor)
        if len(candidates) > 1:
            raise ValueError(
                f'Multiple {kind} sensors on this device; disable duplicates or configure a single remote manually'
            )
        result[kind] = candidates[0].entity_id if candidates else None
        result[kind + '_registry_id'] = candidates[0].id if candidates else None
    return result


def resolve(hass, binding, kind):
    registry_id = binding.get(kind + '_registry_id')
    entry = er.async_get(hass).async_get(registry_id) if registry_id else None
    return entry.entity_id if entry else binding.get(kind)
