# MS-DOS serial bootstrap from FujiNet

Status: `IN PROGRESS`

## Goal

A PC with only MS-DOS `COMMAND.COM` and an FN-RS232 FujiNet on its serial port
gets `FUJINET.SYS` (and any other file) from the FujiNet itself, with no other
computer, floppy or tool. FujiNet plays the host side of the serial bootstrap
whose DOS side is in `repos/fujinet-nio-driver/msdos/bootstrap/` (`BOOTSTRP.BAT`
builds `LOAD.COM`; `LOAD` fetches files in checksummed blocks).

## Context

- Firmware design and use: `repos/fujinet-nio/docs/msdos_bootstrap.md`.
- The DOS side (`stage2.asm`, the printable-stub generator `sendfile.py`,
  the Unicorn harness `test_emu.py`) lives in
  `repos/fujinet-nio-driver/msdos/bootstrap/` (moved from the standalone
  bootstrap repo).
- The firmware shares the FujiBus line the way the TRS-80 loader sender does,
  so fujinet-nio/fujinet-nio#46 (the bootstrap) merges after #45 (the TRS-80
  loader). The DOS side is fujinet-nio/fujinet-nio-driver#11, the utility
  disk's `CONFIG.EXE` fujinet-nio/nio-config#19 and fujinet-nio/nio-core-apps#4.

## Deliverables

- [x] `fujinet-nio`: `io::MsdosBootstrapSender`, `msdos_bootstrap` yaml block,
      `msdos.bootstrap/load/status/cancel/get/set/save` console commands, ESP32
      UART asserts DSR on FN-RS232 boards (fujinet-nio/fujinet-nio#46).
      Verified by unit tests, ESP32 RS-232 build, and an end-to-end run of the
      POSIX firmware against the real `LOAD.COM` in the Unicorn harness.
- [x] Move the DOS side into `repos/fujinet-nio-driver/msdos/bootstrap/`
      (asm, generator, emulator test) with a make target that writes
      `BOOTSTRP.BAT` for the boot image (`make -C msdos bootstrap`,
      `bootstrap-test` needs `unicorn`, `bootstrap-stage2` needs `nasm`).
- [x] `stage2.asm`: send `?NAME\r` (the command-tail name) before each `N`
      until the first block is in, and stop on an `X` while waiting, so
      `LOAD <name>` fetches that file without a console queue.
- [x] `BOOTSTRP.BAT` (was `MKLOAD.BAT`) runs `LOAD.COM` itself, which fetches
      `FUJINET.SYS` and adds its line to `CONFIG.SYS` unless one is there.
- [x] Package `BOOTSTRP.BAT` and `FUJINET.SYS` under
      `distfiles/esp32-data/boot/msdos/bootstrap/` from the workspace boot-image
      build, so `boot_images = msdos` flashes them
      (`scripts/build.sh msdos-bootstrap-files`, also run by `msdos-boot-disk`).
- [x] After `FUJINET.SYS` loads, the PC gets the utility disk (config-nio as
      `CONFIG.EXE` and the `F` tools) on its first free drive letter: MS-DOS
      mode boots `flash:/boot/msdos/autorun.img` while `boot.config_uri` is
      the default. Verified in QEMU; config-nio from the flashed disk was
      also checked on a real PC (2026-12-21).
- [ ] Flash the RS-232 unit (firmware and filesystem, `boot_images = trs80
      msdos`) and set `boot.mode config`, `boot.config_uri
      persist:/boot/autorun.img`, `boot.save`; check the disk on the PC.
      2026-12-21: firmware (fujinet-nio/fujinet-nio#46) and filesystem flashed
      with `boot_images = msdos` only; config-nio on the disk works on a real
      PC. The `trs80` images and the `boot.*` settings are still to do.
- [ ] Start from the PC: `ECHO FUJIBOOT>COM1` at 2400 baud starts the
      bootstrap (listening windows like the Palm cradle's), behind a setting,
      off by default. Needs FujiNet to assert CTS to the PC as well (pin
      naming differs between the S3 and rev0 maps; see `pinmap.cpp`).
- [ ] Real hardware: FN-RS232 + a DOS PC (AT&T 6300 first). Confirm DSR is
      seen (`COPY COM1` receives), find `char_delay_ms` for the 6300, and send
      `FUJINET.SYS`, then boot with it.
- [ ] QEMU acceptance: `repos/fujinet-qemu-msdos` with a DOS image without
      `FUJINET.SYS`, POSIX firmware over TCP serial, `COPY COM1` through
      `BOOTSTRP`, then reboot into the driver.

## Exit criteria

On real hardware, a PC with only `COMMAND.COM` ends with `FUJINET.SYS` in
`CONFIG.SYS`, loaded, and talking FujiBus, using only the FujiNet and its
console.
