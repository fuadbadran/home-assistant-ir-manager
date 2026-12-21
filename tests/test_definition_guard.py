"""Exercise automatic IR definition recovery on a disposable HA config tree."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
import importlib.util
import os
from pathlib import Path
import tempfile
from threading import Barrier
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch


COMPONENT = Path(__file__).resolve().parents[1] / "custom_components/daikin_ir_manager"
FILENAME = "entrance_hall_ir_th.yaml"
spec = importlib.util.spec_from_file_location("definition_guard", COMPONENT / "definition_guard.py")
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)


class DefinitionGuardTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "custom_components/daikin_ir_manager" / FILENAME
        self.source.parent.mkdir(parents=True)
        self.original = (COMPONENT / FILENAME).read_bytes()
        self.source.write_bytes(self.original)
        self.tuya = self.root / "custom_components/tuya_local"
        self.devices = self.tuya / "devices"
        self.devices.mkdir(parents=True)
        self.manifest = self.tuya / "manifest.json"
        self.manifest.write_text('{"domain":"tuya_local","version":"2026.12.0"}')
        (self.devices / "__init__.py").touch()
        (self.devices / "basic_ir_remote.yaml").write_text("name: Basic IR")
        (self.devices / "meter.yaml").write_text("name: Existing power meter")
        self.dest = self.devices / FILENAME

    def recover(self):
        return guard.ensure_definition(self.root, self.source)

    def snapshot(self):
        return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def test_recovers_only_missing_definition_and_is_idempotent(self):
        before = self.snapshot()
        self.assertEqual(self.recover(), "restored")
        expected = {**before, self.dest: self.original}
        self.assertEqual(self.snapshot(), expected)
        identity = self.dest.stat()
        self.assertEqual(self.recover(), "present")
        self.assertEqual(self.snapshot(), expected)
        self.assertEqual(self.dest.stat().st_ino, identity.st_ino)
        self.assertEqual(self.dest.stat().st_mtime_ns, identity.st_mtime_ns)
        # A subsequent upgrade can remove the file again.
        self.dest.unlink()
        self.assertEqual(self.recover(), "restored")
        self.assertEqual(self.snapshot(), expected)

    def test_preserves_different_installed_definition(self):
        self.dest.write_text("name: Upstream replacement")
        before = self.snapshot()
        self.assertEqual(self.recover(), "conflict")
        self.assertEqual(self.snapshot(), before)

    def test_does_not_follow_or_replace_symlinks(self):
        for path in (self.source, self.root / "nonexistent.yaml"):
            with self.subTest(path=path):
                try:
                    self.dest.symlink_to(path)
                except OSError as exc:
                    if getattr(exc, "winerror", None) != 1314:
                        raise
                    # Windows without the symlink privilege. Simulate the path
                    # being a link to an identical file or a missing file.
                    if path.exists():
                        self.dest.write_bytes(self.original)
                    with patch.object(Path, "is_symlink", lambda p: p == self.dest):
                        self.assertEqual(self.recover(), "conflict")
                    self.assertEqual(self.dest.exists(), path.exists())
                    self.dest.unlink(missing_ok=True)
                    continue
                self.assertEqual(self.recover(), "conflict")
                self.assertEqual(self.dest.readlink(), path)
                self.assertEqual(self.source.read_bytes(), self.original)
                self.dest.unlink()

    def test_rejects_changed_backup(self):
        self.source.write_bytes(self.original + b"\n# modified\n")
        before = self.snapshot()
        self.assertEqual(self.recover(), "unsafe")
        self.assertEqual(self.snapshot(), before)

    def test_does_not_create_missing_installation(self):
        self.tuya.rename(self.root / "old_install")
        self.assertEqual(self.recover(), "unsafe")
        self.assertFalse(self.tuya.exists())

    def test_rejects_other_component_manifest(self):
        self.manifest.write_text('{"domain":"other","version":"2026.12.0"}')
        before = self.snapshot()
        self.assertEqual(self.recover(), "unsafe")
        self.assertEqual(self.snapshot(), before)

    def test_skips_incomplete_upgrade(self):
        for file in (self.manifest, self.devices / "__init__.py", self.devices / "basic_ir_remote.yaml"):
            with self.subTest(file=file):
                data = file.read_bytes()
                file.unlink()
                before = self.snapshot()
                self.assertEqual(self.recover(), "unsafe")
                self.assertEqual(self.snapshot(), before)
                file.write_bytes(data)
        self.manifest.write_text('{"domain":')
        self.assertEqual(self.recover(), "unsafe")
        self.assertFalse(self.dest.exists())

    def test_upgrade_wins_if_it_creates_the_file_during_recovery(self):
        before = self.snapshot()
        upstream = b"name: New upstream definition"
        publish = os.link

        def publish_after_upgrade(staging, destination):
            self.assertEqual(staging.read_bytes(), self.original)
            self.assertEqual(destination, self.dest)
            self.dest.write_bytes(upstream)
            publish(staging, destination)

        with patch.object(os, "link", publish_after_upgrade):
            self.assertEqual(self.recover(), "conflict")
        self.assertEqual(self.snapshot(), {**before, self.dest: upstream})

    def test_concurrent_checks_publish_one_intact_file(self):
        before = self.snapshot()
        start = Barrier(6, timeout=10)

        def run(_):
            start.wait()
            return self.recover()

        with ThreadPoolExecutor(max_workers=start.parties) as pool:
            results = list(pool.map(run, range(start.parties)))
        self.assertCountEqual(results, ["restored"] + ["present"] * (start.parties - 1))
        self.assertEqual(self.snapshot(), {**before, self.dest: self.original})


def config_entry(name, kind="entrance_hall_ir_th", state="setup_error", disabled=None):
    return SimpleNamespace(
        entry_id=name, domain="tuya_local", data={"type": kind}, options={},
        disabled_by=disabled, state=SimpleNamespace(value=state),
    )


class ScopedRecoveryTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        install = root / "custom_components/tuya_local"
        devices = install / "devices"
        devices.mkdir(parents=True)
        (install / "manifest.json").write_text('{"domain":"tuya_local","version":"2026.12.0"}')
        (devices / "__init__.py").touch()
        (devices / "basic_ir_remote.yaml").touch()
        self.target = devices / FILENAME
        self.storage = root / ".storage"
        self.storage.mkdir()
        self.saved = {}
        self.entries = {}
        for i in range(13):
            name = f"ir{i}"
            self.entries[name] = config_entry(name)
            saved = self.storage / f"daikin_ir_manager.{name}"
            self.saved[saved] = str((i % 2, "cool", 20 + i % 9, i % 4, "pending timer"))
            saved.write_text(self.saved[saved])
        for item in (config_entry("healthy", state="loaded"),
                     config_entry("meter", kind="meter"), config_entry("disabled", disabled="user"),
                     config_entry("wifi", state="setup_retry"), config_entry("other", kind="basic_ir_remote"),
                     config_entry("in_progress", state="setup_in_progress")):
            self.entries[item.entry_id] = item
        self.reload = AsyncMock(return_value=True)
        self.hass = SimpleNamespace(
            config=SimpleNamespace(config_dir=str(root)), is_stopping=False,
            async_add_executor_job=asyncio.to_thread,
            config_entries=SimpleNamespace(
                async_entries=lambda domain: list(self.entries.values()),
                async_get_entry=self.entries.get, async_reload=self.reload,
            ),
            services=SimpleNamespace(async_call=AsyncMock()),
        )
        self.guard = guard.DefinitionGuard(self.hass)

    def tearDown(self):
        self.hass.services.async_call.assert_not_called()
        self.assertEqual({p:p.read_text() for p in self.storage.iterdir()}, self.saved)

    async def test_missing_file_only_reloads_failed_matching_entries_once(self):
        await asyncio.gather(self.guard.check(), self.guard.check())
        await self.guard.check()
        self.assertEqual(self.target.read_bytes(), (COMPONENT / FILENAME).read_bytes())
        self.assertEqual([x.args[0] for x in self.reload.await_args_list], [f"ir{i}" for i in range(13)])

    async def test_no_broad_retry_for_present_or_replaced_file(self):
        self.target.write_bytes((COMPONENT / FILENAME).read_bytes())
        await self.guard.check()
        self.target.write_text("name: New definition")
        with self.assertLogs("definition_guard", level="WARNING"):
            await self.guard.check()
        self.reload.assert_not_called()
        self.assertEqual(self.target.read_text(), "name: New definition")

    async def test_no_registered_type_or_stopping_has_no_side_effects(self):
        self.hass.is_stopping = True
        await self.guard.check()
        self.hass.is_stopping = False
        self.entries = {"meter": config_entry("meter", kind="meter")}
        await self.guard.check()
        self.assertFalse(self.target.exists())
        self.reload.assert_not_called()

    async def test_rechecks_entries_and_isolates_failures(self):
        async def reload_one(entry_id):
            if entry_id == "ir0":
                self.entries["ir1"].state.value = "loaded"
                self.entries["ir2"].disabled_by = "user"
                self.entries.pop("ir3")
                self.entries["ir4"].options["type"] = "basic_ir_remote"
                raise RuntimeError("Test reload failed")
            return True
        self.reload.side_effect = reload_one
        with self.assertLogs("definition_guard", level="ERROR"):
            await self.guard.check()
        self.assertEqual([x.args[0] for x in self.reload.await_args_list],
                         ["ir0"] + [f"ir{i}" for i in range(5, 13)])
