"""Install a downloaded checkout. Never edits YAML or restarts HA."""

import argparse
import shutil
from datetime import datetime, timezone
from pathlib import Path


def install(config, backup=False):
    root = Path(config).resolve(strict=True)
    if not (root / 'configuration.yaml').is_file():
        raise ValueError('Choose the Home Assistant config directory containing configuration.yaml')
    source = Path(__file__).resolve().parents[1] / 'custom_components/daikin_ir_manager'
    target = root / 'custom_components/daikin_ir_manager'
    target.parent.mkdir(exist_ok=True)
    if target.exists():
        if not backup:
            raise ValueError('Component exists. Use --backup-existing to preserve and replace it')
        backup_path = (
            root
            / 'backups'
            / ('daikin_ir_manager-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
        )
        backup_path.parent.mkdir(exist_ok=True)
        shutil.copytree(target, backup_path)
    # Merge only this component directory and retire the two obsolete bundled
    # files after backing up. Never touch Tuya Local's own directories or www.
    shutil.copytree(
        source, target, dirs_exist_ok=True, ignore=shutil.ignore_patterns('__pycache__', '*.pyc')
    )
    for retired in ('definition_guard.py', 'entrance_hall_ir_th.yaml'):
        (target / retired).unlink(missing_ok=True)
    print(
        f'Installed: {target}\nNo YAML, Tuya credentials, dashboards or other components changed. Restart HA when convenient, then click Add to Home Assistant.'
    )


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True)
    parser.add_argument('--backup-existing', action='store_true')
    args = parser.parse_args()
    install(args.config, args.backup_existing)
