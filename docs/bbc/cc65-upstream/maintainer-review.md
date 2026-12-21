# BBC Micro target for cc65: notes for maintainers

Branch: `bbc-upstream` (12 commits on `upstream/master`, 84 files, +4733/-21).
The compiler, assembler, linker and the other tools are untouched: the branch
adds a library, a linker config, headers, docs and test-list entries only.

Origin: this is Dominic Beesley's BBC work (cc65 issue #812), brought up to
date, cleaned to the Contributing.md rules, and completed so that `targettest`
and `samples` build.

## What it adds

| Area | Files |
|---|---|
| Runtime library | `libsrc/bbc/*` (crt0, conio, file and directory I/O, time, errors, `os*` helpers) |
| Linker config | `cfg/bbc.cfg` |
| Headers | `include/bbc.h`; `__BBC__` hook in `include/target.h`; `CLOCKS_PER_SEC` in `include/time.h` |
| MOS definitions | `asminc/oslib/*.inc` (OSBYTE, OSWORD, OSFILE, OSGBPB, OSARGS, OSFSC, VDU variables) |
| Docs | `doc/bbc.sgml`, entry in `doc/index.sgml` |
| Build | `bbc` added to `TARGETS` in `libsrc/Makefile`; `EXELIST_bbc` in `samples` and `targettest` |

## Conventions followed

* 4-space indentation, no tabs, no trailing whitespace, final newline.
* Identifier rule: C-callable functions are `_bbc_name` (C name `bbc_name`,
  declared in `bbc.h`); assembly-only helpers are `bbc_name` with no
  underscore. The only non-standard single-underscore exports left are
  `_OSWRCH` and `_OSASCI`, declared in `bbc.h`.
* Standard library behaviour (`remove`, `rename`, `chdir`, `exec`, directory
  functions, `cpeekc`, `cpeeks`) is implemented through OSFILE, OSGBPB,
  OSBYTE and OSCLI (`*RENAME`, `*DIR`, `*RUN`), because the MOS has no calls
  for them.
* MOS errors map to `errno` through `___osmaperrno` with a DFS table.

## Not implemented

| Item | Why |
|---|---|
| `cpeekcolor`, `cpeekrevers` | The MOS cannot read colour or reverse attributes back |
| `getcwd` | No MOS call returns the current directory |
| `clock_settime` | Not implemented |
| tgi, joystick, mouse, serial, extended memory drivers | No drivers written |
| `targettest` programs left out of `EXELIST_bbc` | `clock-test`, `cpeek-test`, `deb`, `em-test`, `ft`, `joy-test`, `mouse-test`, `ser-test` |
| `d_blocks`, `d_type`, `d_off` in `dir-test` | Not available from OSGBPB; those parts are `#ifdef`ed out |

Also: `CH_F8`/`CH_F9` equal the cursor-left/right codes (&88/&89) on this
machine, so the `conio` test guards that case.

## Memory layout

* Zero page: `$70`-`$8F` (the 32 bytes the MOS reserves for user programs;
  BASIC leaves them alone). The runtime uses 26.
* Default start address `$0E00` (PAGE on the Master series). A Model B with
  DFS needs `--start-addr 0x1900`. `__HIMEM__` defaults to `$7200`, which
  suits mode 7 only; override at link time for other modes.

## Bugs fixed relative to the original

* `clock()` dropped a byte of the result.
* `eio()` looped forever.
* Several wrong key and colour constants in `bbc.h`.
* `___osmaperrno` and `__sys_oserrlist` were stubs.

## Testing

Upstream CI mimic on this branch passes: `make checkstyle`, `make sorted`,
bin with `-Werror`, util, all libraries, `checksp`, samples and targettest for
all platforms. Not run: `make test` (sim65 exercises no BBC code) and
`make doc` (linuxdoc unavailable here), so the SGML is unbuilt.

Runtime evidence is outside this tree, since it needs emulators upstream CI
does not have: 57 soft65c02 unit suites (444 checks) and 36 Beebium integration
tests (BBC Micro and Master, several modes), which run these libraries. The
`bbc` build of `targettest` and `samples` is checked in upstream CI terms
(build only).

## Questions for maintainers

1. Is a library-only target with build-only CI acceptable, or do you want a
   simulator-backed test?
2. Do you prefer `$70` zero page and `$0E00` start as defaults?
3. Is `asminc/oslib/*.inc` an acceptable place for MOS definitions?
4. One PR or split (core library, then docs/test-list)?

## Out of tree

A ROM-backed variant (`bbc-clib`) and a C OSLib layer live on separate
downstream branches and are not part of this proposal.
