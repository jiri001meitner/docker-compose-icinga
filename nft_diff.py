#!/usr/bin/env python3
"""
nft_diff.py — deklarativní diff nftables: COMPLETE minus GLOBAL.

Nové:
  • Single-file „clean“ mód: 1 vstup → normalizovaný výstup
    (xt→masquerade/dnat/snat, counters→counter).
  • Robustní regexy pro `xt target ...` a volitelné mezery u `to:`.
  • Dopočet chybějícího DNAT cíle z `table ip6 filter` (Docker):
    z řádků `ip6 daddr <ADDR> ... (tcp|udp) dport <PORT> ... accept`
    odvodí cíl a přepíše `xt target "DNAT"` → `dnat to [ADDR]:PORT`.

Dvouargumentový mód:
  • Normalizace:
      - `xt target "MASQUERADE"`  → `masquerade`
      - `xt target "DNAT" to:DEST` → `dnat to DEST`
      - `xt target "SNAT" to:DEST` → `snat to DEST`
      - `counter packets N bytes N` → `counter`
  • Výstup = jen nové tabulky/řetězy/pravidla oproti GLOBAL.
"""

from __future__ import annotations

import sys

from nft_diff_ruleset import Ruleset
from nft_diff_text import input_filter


def _read_file_or_stdin(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

def main(argv: list[str]) -> int:
    """
    CLI:

      ./nft_diff.py GLOBAL.nft COMPLETE.nft  → diff (po normalizaci)
      ./nft_diff.py FILE.nft                 → pouze normalizace (clean mód)
      ./nft_diff.py -                        → normalizace STDIN → STDOUT
    """
    if len(argv) == 2:
        try:
            txt = _read_file_or_stdin(argv[1])
        except OSError as exc:
            sys.stderr.write(f"Chyba při čtení: {exc}\n")
            return 1
        sys.stdout.write(input_filter(txt))
        return 0

    if len(argv) != 3:
        sys.stderr.write(
            f"Použití: {argv[0]} GLOBAL.nft COMPLETE.nft\n"
            f"       nebo: {argv[0]} FILE.nft\n"
        )
        return 2

    try:
        glob_txt = _read_file_or_stdin(argv[1])
        comp_txt = _read_file_or_stdin(argv[2])
    except OSError as exc:
        sys.stderr.write(f"Chyba při čtení: {exc}\n")
        return 1

    try:
        glob_txt = input_filter(glob_txt)
        comp_txt = input_filter(comp_txt)
        base = Ruleset.parse(glob_txt)
        comp = Ruleset.parse(comp_txt)
    except ValueError as exc:
        sys.stderr.write(f"Chyba při parsování: {exc}\n")
        return 1

    delta = comp.render_declarative_delta(base)
    sys.stdout.write(delta)
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv))
