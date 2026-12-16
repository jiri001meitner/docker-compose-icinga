"""Normalizace vstupu nft_diff: komentáře, mezery, `xt target` a čítače.

Viz nft_diff.py: `xt target "MASQUERADE"` → `masquerade`, `xt target "DNAT"/"SNAT"
to:DEST` → `dnat/snat to DEST`, `counter packets N bytes N` → `counter`
a dopočet chybějícího cíle DNAT z `table ip6 filter` (Docker).
"""

from __future__ import annotations

import re


def strip_comments(text: str) -> str:
    """Remove /*...*/, //..., #... comments."""
    no_block = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
    out_lines: list[str] = []
    for line in no_block.splitlines():
        line = re.sub(r"\s*//.*$", "", line)
        line = re.sub(r"\s*#.*$", "", line)
        out_lines.append(line)
    return "\n".join(out_lines)

def normalize_spaces(s: str) -> str:
    """Collapse whitespace into single spaces and strip ends."""
    return re.sub(r"\s+", " ", s.strip())

def normalize_rule(s: str) -> str:
    """Normalize a rule for equality compare (ignore ';' at end, spaces)."""
    s = s.strip()
    s = s.removesuffix(";")
    return normalize_spaces(s)

# -------------------------- cleaning & inference -------------------

def _fix_xt_dnat_without_to(text: str) -> str:
    """
    `xt target "DNAT"` bez `to:` → zkus odvodit cíl z `filter` accept řádků:
      ip6 daddr <ADDR> ... (tcp|udp) dport <PORT> ... accept
    Pak přepiš na `dnat to [ADDR]:PORT`. Jinak ponech beze změny.
    """
    mapping: dict[tuple[str, str], set[str]] = {}
    for m in re.finditer(
        r'ip6\s+daddr\s+([^\s]+).*?\b(tcp|udp)\s+dport\s+(\d+).*?\baccept\b',
        text,
    ):
        addr, proto, port = m.group(1), m.group(2), m.group(3)
        mapping.setdefault((proto, port), set()).add(addr)

    out_lines: list[str] = []
    for line in text.splitlines():
        bad = 'xt target "DNAT"' in line and 'to:' not in line
        if bad and 'dnat to' not in line:
            m = re.search(r'\b(tcp|udp)\s+dport\s+(\d+)\b', line)
            if m:
                proto, port = m.group(1), m.group(2)
                addrs = mapping.get((proto, port), set())
                if len(addrs) == 1:
                    addr = next(iter(addrs))
                    if ':' in addr and not (addr.startswith('[') and addr.endswith(']')):
                        addr_fmt = f'[{addr}]'
                    else:
                        addr_fmt = addr
                    line = line.replace(
                        'xt target "DNAT"', f'dnat to {addr_fmt}:{port}'
                    )
        out_lines.append(line)
    return "\n".join(out_lines)

def input_filter(text: str) -> str:
    """
    Normalizace vstupu (nahrazuje dřívější `nft_cleaning`):
      - `xt target "MASQUERADE"` → `masquerade`
      - `xt/SNAT|DNAT to:DEST`   → `snat|dnat to DEST`
      - `counter packets N bytes N` → `counter`
      - doplnění DNAT `to` z filter/DOCKER accept pravidel
    """
    xt_nat_re = re.compile(
        r'\bxt\s+target\s+"?(DNAT|SNAT|MASQUERADE)"?'
        r'(?:\s+to\s*:\s*([^\s;]+))?(?=\s|;|$)'
    )

    def _xt_nat_sub(m: re.Match) -> str:
        tgt = m.group(1)
        to = m.group(2)
        if tgt == "MASQUERADE":
            return "masquerade"
        if tgt == "DNAT":
            return f"dnat to {to}" if to else m.group(0)
        if tgt == "SNAT":
            return f"snat to {to}" if to else m.group(0)
        return m.group(0)

    text = xt_nat_re.sub(_xt_nat_sub, text)
    text = re.sub(r"\bcounter\s+packets\s+\d+\s+bytes\s+\d+\b", "counter", text)
    text = _fix_xt_dnat_without_to(text)
    return text
