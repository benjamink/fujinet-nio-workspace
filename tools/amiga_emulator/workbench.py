"""Interactive development front end to the existing profile loader and runner."""
from __future__ import annotations

import argparse
import fcntl
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import tempfile

from nio_build.amiga_config import load_profile, encode_dir_mounts, sync_development_share
from .run import AmigaRunner, parse_args, ROOT


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


def cli_copy(source: Path, directory: Path) -> Path:
    if source.suffix.lower() not in ('.adf', '.hdf'):
        raise SystemExit('--cli supports unpartitioned ADF/HDF images, not VHD/RDB images')
    target = directory / ('cli' + source.suffix)
    shutil.copyfile(source, target)
    startup = directory / 'Startup-Sequence'
    startup.write_text(
        'Path C: SYS:System S: ADD\n'
        'Stack 16384\n'
        'NIO:fujinet-load-resident NIO:fujinet-nio.device fujinet-nio.device\n'
        'Echo "NIO: ready. Application files are on APP: when --app is supplied."\n'
        'Avail\n', encoding='ascii')
    # Only the disposable copy is modified. Return to the boot CLI; no LoadWB/EndCLI.
    for command in (['delete', 's/Startup-Sequence'],
                    ['write', str(startup), 's/Startup-Sequence']):
        subprocess.run(['xdftool', str(target), *command], check=True)
    return target


def app_share(path: str, shares: list[dict]) -> dict:
    directory = Path(path).expanduser().resolve()
    if not directory.is_dir():
        raise SystemExit(f'Application directory not found: {directory}')
    if any(c in str(directory) for c in ';,\n\r'):
        raise SystemExit('Application path contains an unsupported UAE mount separator')
    if any(s['volume'].upper() == 'APP' for s in shares):
        raise SystemExit('Profile already defines APP:')
    used = {s['device'].upper() for s in shares} | {'DH0'}
    unit = next(i for i in range(1, 100) if f'DH{i}' not in used)
    return dict(device=f'DH{unit}', volume='APP', path=str(directory),
                writable=True, bootpri=-128)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile', '--workbench', default='wb13-a500')
    parser.add_argument('--config', type=Path, default=ROOT / 'configs/amiga/workbenches.yaml')
    parser.add_argument('--app', help='Host build directory mounted read/write as APP:')
    parser.add_argument('--cli', action='store_true', help='Boot a disposable ADF/HDF copy without LoadWB, registering the NIO broker')
    parser.add_argument('--no-build', action='store_true', help='Use the existing profile-specific NIO package')
    parser.add_argument('--timeout', type=float, default=0, help='Optional session duration in seconds')
    args = parser.parse_args(argv)
    # Use the shared environment, including licensed paths and configured tools.
    raw = subprocess.check_output(['bash', '-c', 'set -a; source "$1" >/dev/null; env -0',
                                   'bash', str(ROOT / 'scripts/env.sh')])
    os.environ.update(dict(item.decode().split('=', 1) for item in raw.split(b'\0') if item))
    profile = load_profile(args.config, args.profile, ROOT, dict(os.environ))
    shares = list(profile.get('shares', []))
    if args.app:
        shares.append(app_share(args.app, shares))
    if not any(s['volume'].upper() == 'NIO' for s in shares):
        raise SystemExit('Selected profile must include a NIO: artifact share')
    disk = Path(profile.get('harddrive') or profile.get('disk', '')).resolve()
    if not disk.is_file():
        raise SystemExit(f'Workbench disk not found: {disk}')
    base = ROOT / 'build/amiga-sessions'
    base.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix='session-', dir=base))
    # Hold a lock on persistent media for the entire session. CLI copies can coexist.
    with disk.open('rb') as media:
        try:
            fcntl.flock(media, fcntl.LOCK_SH | fcntl.LOCK_NB if args.cli else fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit('This Workbench disk is already in use by this launcher; choose a duplicate profile')
        if not args.no_build:
            artifact = profile.get('artifact_profile')
            if not artifact:
                raise SystemExit('Profile needs artifact_profile (or use --no-build)')
            # Serialize shared artifact builds between simultaneous launches.
            with (base / 'artifacts.lock').open('w') as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                subprocess.run([str(ROOT / 'scripts/amiga-artifacts'), artifact], check=True)
        for share in shares:
            if share.get('sync'):
                sync_development_share(ROOT, Path(share['path']))
        nio = Path(next(s['path'] for s in shares if s['volume'].upper() == 'NIO'))
        for name in ('fujinet-load-resident', 'fujinet-nio.device'):
            if not (nio / name).is_file():
                raise SystemExit(f'Missing NIO artifact: {nio / name}')
        if args.cli:
            disk = cli_copy(disk, work)
        for key, variable in (('kickstart', 'AMIBERRY_KICKSTART'), ('rom_key', 'AMIBERRY_ROM_KEY'),
                              ('uae_config', 'AMIBERRY_UAE_CONFIG'), ('fast_file_system', 'AMIBERRY_FAST_FILE_SYSTEM')):
            if profile.get(key):
                os.environ[variable] = profile[key]
            elif key != 'fast_file_system':
                os.environ.pop(variable, None)
        nio_port, amiga_port = free_port(), free_port()
        while amiga_port == nio_port:
            amiga_port = free_port()
        os.environ.update(AMIGA_RUN_DIR=str(work), AMIBERRY_SERIAL_MODE='tcp',
                          AMIBERRY_HOST='127.0.0.1', FUJINET_HOST='127.0.0.1',
                          FUJINET_NIO_PORT=str(nio_port), AMIBERRY_PORT=str(amiga_port),
                          AMIBERRY_DIR_MOUNTS=encode_dir_mounts(shares),
                          AMIBERRY_EXTRA_SETTINGS=';'.join(f'{k}={v}' for k,v in profile['settings'].items()),
                          AMIBERRY_DISK_KIND='harddrive' if 'harddrive' in profile else 'floppy')
        for variable in ('AMIBERRY_LOG', 'NIO_LOG', 'BRIDGE_LOG', 'AMIBERRY_SKIP_NIO', 'AMIBERRY_EXTRA_ARGS'):
            os.environ.pop(variable, None)
        (work / 'session.json').write_text(json.dumps(dict(profile=args.profile, disk=str(disk),
            settings=profile['settings'], shares=shares, nio_port=nio_port, amiga_port=amiga_port), indent=2))
        print(f"Profile: {args.profile}\nSession: {work}\nNIO port: {nio_port}; Amiberry serial port: {amiga_port}", flush=True)
        if not args.cli:
            print('In the guest: NIO:fujinet-load-resident NIO:fujinet-nio.device fujinet-nio.device', flush=True)
        runner = AmigaRunner(parse_args(['--disk', str(disk), '--timeout', str(args.timeout)]))
        def terminate(_signum, _frame):
            raise SystemExit(130)

        signal.signal(signal.SIGTERM, terminate)
        try:
            return runner.run()
        except KeyboardInterrupt:
            return 130
        finally:
            runner.cleanup()
