**Title:** Proposal: BBC Micro target (`bbc`), ready for review

Hello. I'd like to propose adding a `bbc` target for the Acorn BBC Micro and Master series. It builds on Dominic Beesley's earlier work, which is discussed in #812. I have brought it up to date with current master, completed it and tested it, and I'd like to check the scope with you before opening a pull request, as Contributing.md asks.

**What it is**

The branch is `bbc-upstream` at https://github.com/fujinet-nio/cc65/tree/bbc-upstream, three commits on current `master`:

1. the target: `libsrc/bbc`, `cfg/bbc.cfg`, `include/bbc.h`, MOS definitions in `asminc/oslib`, and `CLOCKS_PER_SEC` in `time.h`
2. `bbc` entries in the `samples` and `targettest` lists
3. `doc/bbc.sgml`

No compiler, assembler, linker or other tool is changed.

**Status**

* `make checkstyle`, `make sorted`, the `-Werror` tool build, all libraries, `checksp`, and the samples and targettest builds pass.
* `make doc` builds `bbc.sgml` cleanly.
* At runtime the library is tested outside this tree in emulators (soft65c02 unit tests and Beebium integration tests, Model B and Master). Those need tools your CI doesn't have, so the cc65 side of the proposal is build-only.

**Not implemented**

`cpeekcolor` and `cpeekrevers` (the MOS can't read those back), `getcwd`, `clock_settime`, and the tgi, joystick, mouse, serial and extended-memory drivers. Eight `targettest` programs are left out of the bbc list because of these; they are named in `doc/bbc.sgml`. A few directory fields (`d_blocks`, `d_type`, `d_off`) are unavailable from the MOS and are excluded in `dir-test`.

**Questions**

1. Is a library-only target with build-only CI acceptable, or would you want something simulator-backed?
2. Are you happy with zero page at `$70`–`$8F` (the area the MOS reserves for user programs) and a default start address of `$0E00` with `__HIMEM__` at `$7200`? Both can be overridden at link time.
3. Is `asminc/oslib/*.inc` an acceptable home for the MOS definitions?
4. One pull request, or split?

Thanks for any guidance.
