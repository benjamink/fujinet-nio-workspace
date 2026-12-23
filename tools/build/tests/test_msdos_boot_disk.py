from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from nio_build.context import BuildContext
from nio_build.runner import Runner
from nio_build.tasks import Build, build_tasks


def make_build(root: Path) -> Build:
    env = {name: str(root / name) for name in (
        "FUJINET_NIO_LIB", "FUJINET_NIO_DRIVER", "NIO_CONFIG", "NIO_CORE_APPS", "FUJINET_NIO",
        "PDCURSES_DIR", "PDCURSES_MSDOS_LIB", "NIO_LOG_DIR", "NIO_IMAGE_DIR")}
    build = Build(BuildContext(root, env))
    build.runner = Mock(spec=Runner)
    dos = root / "FUJINET_NIO_DRIVER" / "build" / "dos"
    dos.mkdir(parents=True)
    (dos / "fujinet.sys").write_bytes(b"driver")
    (dos / "BOOTSTRP.BAT").write_bytes(b"ECHO\r\n")
    return build


class MsdosBootstrapFilesTests(unittest.TestCase):
    def test_builds_the_driver_and_batch_file_then_installs_both_for_flash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build = make_build(root)
            build_tasks(build)["msdos-bootstrap-files"].action(build)
            calls = build.runner.run.call_args_list
            self.assertEqual([call.args[0] for call in calls], [
                "msdos-driver-clean", "msdos-driver-build", "msdos-bootstrap"])
            self.assertIn("msdos-bootstrap", calls[2].args[1])
            out = root / "FUJINET_NIO" / "distfiles" / "esp32-data" / "boot" / "msdos" / "bootstrap"
            self.assertEqual((out / "FUJINET.SYS").read_bytes(), b"driver")
            self.assertEqual((out / "BOOTSTRP.BAT").read_bytes(), b"ECHO\r\n")


class MsdosBootDiskTests(unittest.TestCase):
    def test_builds_config_nio_before_the_disk_and_the_bootstrap_files_after(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build = make_build(root)
            build_tasks(build)["msdos-boot-disk"].action(build)
            names = [call.args[0] for call in build.runner.run.call_args_list]
            self.assertEqual(names, [
                "pdcurses-msdos", "config-msdos", "boot-disk-msdos",
                "msdos-driver-clean", "msdos-driver-build", "msdos-bootstrap"])


if __name__ == "__main__":
    unittest.main()
