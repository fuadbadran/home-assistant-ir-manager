"""Recover the known IR + temperature + humidity definition after a Tuya Local update."""

import asyncio
from datetime import timedelta
import hashlib
import json
import logging
import os
from pathlib import Path
import tempfile

_LOGGER = logging.getLogger(__name__)
_TYPE = "entrance_hall_ir_th"
_SOURCE = Path(__file__).with_name(f"{_TYPE}.yaml")
_SHA256 = "3fab34b6a218082846250a1a28b3edfa40861b9a7b117753edbc230f9b959106"
_INTERVAL = timedelta(minutes=5)


def _installed_status(target: Path, content: bytes) -> str:
    if (not target.is_symlink() and target.is_file()
            and target.stat().st_size == len(content) and target.read_bytes() == content):
        return "present"
    return "conflict"


def ensure_definition(config_dir: Path, source: Path) -> str:
    """Publish a complete, verified file only if its exact path is vacant."""
    components = config_dir / "custom_components"
    root = components / "tuya_local"
    devices = root / "devices"
    if any(p.is_symlink() or not p.is_dir() for p in (components, root, devices)):
        return "unsafe"
    manifest = root / "manifest.json"
    for path in (manifest, devices / "__init__.py", devices / "basic_ir_remote.yaml", source):
        if path.is_symlink() or not path.is_file():
            return "unsafe"
    try:
        info = json.loads(manifest.read_text(encoding="utf-8"))
    except ValueError:
        return "unsafe"
    if not isinstance(info, dict) or info.get("domain") != "tuya_local" or not info.get("version"):
        return "unsafe"
    content = source.read_bytes()
    if hashlib.sha256(content).hexdigest() != _SHA256:
        return "unsafe"
    target = devices / _SOURCE.name
    if target.is_symlink() or target.exists():
        return _installed_status(target, content)

    # The temporary file is outside the YAML scan. A hard link publishes
    # atomically and fails if an updater has created the destination meanwhile.
    tmp = tempfile.NamedTemporaryFile(dir=devices, prefix=".ir_th_", delete=False)
    staging = Path(tmp.name)
    try:
        with tmp as output:
            output.write(content)
            output.flush()
            os.fsync(output.fileno())
        try:
            os.link(staging, target)
        except FileExistsError:
            return _installed_status(target, content)
        return "restored"
    finally:
        staging.unlink(missing_ok=True)


def _matches(entry):
    return (
        entry is not None and entry.domain == "tuya_local" and entry.disabled_by is None
        and entry.options.get("type", entry.data.get("type")) == _TYPE
    )


class DefinitionGuard:
    """One guard per HA instance. Never call remote or climate services."""

    def __init__(self, hass):
        self.hass = hass
        self._lock = asyncio.Lock()
        self._last_result = None

    async def check(self, _event=None):
        if self._lock.locked() or self.hass.is_stopping:
            return
        async with self._lock:
            manager = self.hass.config_entries
            ids = [e.entry_id for e in manager.async_entries("tuya_local") if _matches(e)]
            if not ids:
                return
            try:
                result = await self.hass.async_add_executor_job(
                    ensure_definition, Path(self.hass.config.config_dir), _SOURCE
                )
            except OSError:
                if self._last_result != "io_error":
                    _LOGGER.exception("Could not check the Tuya Local IR definition")
                self._last_result = "io_error"
                return
            if result in ("unsafe", "conflict") and result != self._last_result:
                _LOGGER.warning("Skipped Tuya Local IR recovery (%s). Check the installed definition and layout", result)
            self._last_result = result
            if result != "restored":
                return
            _LOGGER.info("Restored the missing Tuya Local IR definition")
            for entry_id in ids:
                if self.hass.is_stopping:
                    return
                entry = manager.async_get_entry(entry_id)
                # Recheck after each await. HA owns retries for unavailable hubs.
                if not _matches(entry) or entry.state.value != "setup_error":
                    continue
                try:
                    if not await manager.async_reload(entry_id):
                        _LOGGER.warning("An IR remote did not reload after definition recovery")
                except Exception:
                    _LOGGER.exception("Failed to reload an IR remote after definition recovery")


def register_guard(hass):
    """Register once from integration setup, outside the climate entry lifecycle."""
    from homeassistant.const import EVENT_HOMEASSISTANT_STOP
    from homeassistant.core import callback
    from homeassistant.helpers.event import async_track_time_interval
    from homeassistant.helpers.start import async_at_started

    guard = DefinitionGuard(hass)

    async def started(_hass):
        cancel = async_track_time_interval(hass, guard.check, _INTERVAL)

        @callback
        def stop(_event):
            cancel()

        hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, stop)
        await guard.check()

    async_at_started(hass, started)
