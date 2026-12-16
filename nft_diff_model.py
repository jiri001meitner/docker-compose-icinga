"""Datový model nft_diff (řetěz, tabulka) a čtení těla tabulky."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from nft_diff_text import normalize_rule


@dataclass
class Chain:
    """Single nftables chain with preserved indentation and order."""
    name: str
    indent: str
    header_lines: list[str] = field(default_factory=list)
    rules: list[str] = field(default_factory=list)
    blank_between_header_and_rules: bool = False
    _norm_rules: set[str] = field(default_factory=set, init=False, repr=False)

    def finalize(self) -> None:
        """Compute normalized rule set once for comparisons."""
        self._norm_rules = {normalize_rule(ln.lstrip()) for ln in self.rules}

    def normalized_rules(self) -> set[str]:
        """Expose normalized rule set for external comparison."""
        return set(self._norm_rules)

    def diff_rules_originals(self, other: Chain | None) -> list[str]:
        """
        Return ORIGINAL rule lines present here but not in `other`.
        Comparison uses normalized forms. Order preserved from self.
        """
        if other is None:
            return list(self.rules)
        other_norm = other.normalized_rules()
        return [ln for ln in self.rules
                if normalize_rule(ln.lstrip()) not in other_norm]

@dataclass
class Table:
    """nftables table consisting of ordered chains."""
    family: str
    name: str
    indent: str
    chains_in_order: list[str] = field(default_factory=list)
    chains: dict[str, Chain] = field(default_factory=dict)

    def key(self) -> tuple[str, str]:
        """Key usable in dicts/maps."""
        return (self.family, self.name)


def _find_matching_brace(text: str, open_pos: int) -> int:
    """Given index of '{', return index of matching '}'."""
    if text[open_pos] != "{":
        raise ValueError("brace scan requires position at '{'")
    depth = 0
    for pos in range(open_pos, len(text)):
        char = text[pos]
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return pos
    raise ValueError("unmatched '{' found")

def _parse_table_body_into(body: str, table: Table) -> None:
    """Parse table body and fill `table` with chains (preserve formatting)."""
    idx = 0
    while True:
        match = re.search(
            r"(^[ \t]*)chain\s+(\S+)\s*\{",
            body[idx:],
            flags=re.MULTILINE,
        )
        if not match:
            break
        indent, cname = match.group(1), match.group(2)
        brace_start = idx + match.end() - 1
        brace_end = _find_matching_brace(body, brace_start)
        chain = Chain(name=cname, indent=indent)
        saw_header = False
        pending_blank = False
        for line in body[brace_start + 1 : brace_end].splitlines():
            line = line.rstrip()
            if not line.strip():
                if saw_header and not chain.rules:
                    pending_blank = True
                continue
            content = line.lstrip()
            is_header = content.endswith(";") and (
                content.startswith(("type ", "policy ", "flags "))
                or " hook " in f" {content} "
                or " priority " in f" {content} "
            )
            if is_header and not chain.rules:
                chain.header_lines.append(line)
                saw_header = True
            else:
                if saw_header and pending_blank:
                    chain.blank_between_header_and_rules = True
                    pending_blank = False
                chain.rules.append(line)
        table.chains[cname] = chain
        table.chains_in_order.append(cname)
        idx = brace_end + 1
        if idx >= len(body):
            break
