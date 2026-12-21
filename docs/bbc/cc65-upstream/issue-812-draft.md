Hi all. I've picked up Dominic's BBC Micro work and brought it up to date with current master, with the following aims:

* the `bbc` target only: a library, `cfg/bbc.cfg`, `include/bbc.h`, `doc/bbc.sgml`; no compiler or tool changes
* passes `checkstyle`, `sorted`, the `-Werror` tool build, and builds `samples` and `targettest` (a subset of `targettest`; the programs needing drivers or unavailable MOS calls are left out and listed in the doc)
* runtime-tested separately in emulators (soft65c02 unit tests, Beebium integration tests)

Before opening a PR, could the maintainers say whether this scope is welcome and whether you would like it as a single PR or split? There is a short review note listing what is and isn't implemented.
