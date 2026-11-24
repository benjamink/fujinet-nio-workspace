"""Development launcher contracts; no emulator needed."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from amiga_emulator.workbench import app_share, cli_copy, free_port
from nio_build.amiga_config import load_profile


class WorkbenchTests(unittest.TestCase):
    def test_app_allocates_next_free_device_and_preserves_spaces(self):
        with tempfile.TemporaryDirectory(prefix='app build ') as d:
            share = app_share(d, [dict(device='DH1', volume='NIO')])
            self.assertEqual(share['device'], 'DH2')
            self.assertEqual(share['path'], str(Path(d).resolve()))
            self.assertEqual(share['volume'], 'APP')
            self.assertTrue(share['writable'])
            with self.assertRaises(SystemExit):
                app_share(d, [share])
        with self.assertRaises(SystemExit):
            app_share(d, [])

    def test_cli_only_modifies_copy(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            disk = root / 'original.hdf'
            disk.write_bytes(b'original')
            work = root / 'run'
            work.mkdir()
            with patch('amiga_emulator.workbench.subprocess.run') as run:
                copy = cli_copy(disk, work)
            self.assertEqual(disk.read_bytes(), b'original')
            self.assertEqual(copy.read_bytes(), b'original')
            self.assertTrue(all(c.args[0][1] == str(copy) for c in run.call_args_list))
            startup = (work / 'Startup-Sequence').read_text()
            self.assertIn('NIO:fujinet-load-resident', startup)
            self.assertNotIn('LoadWB', startup)
            self.assertNotIn('EndCLI', startup)
            with self.assertRaises(SystemExit):
                cli_copy(root / 'original.vhd', work)

    def test_minimum_profiles(self):
        root = Path(__file__).resolve().parents[3]
        for name in ('wb13-a500', 'wb13-a500-2'):
            p = load_profile(root/'configs/amiga/workbenches.yaml', name, root)
            self.assertEqual(p['settings']['chipmem_size'], '1')
            self.assertEqual(p['settings']['bogomem_size'], '2')
            self.assertEqual(p['settings']['fastmem_size'], '0')
            self.assertEqual(p['settings']['cpu_speed'], 'real')

    def test_port(self):
        self.assertTrue(1024 < free_port() < 65536)
