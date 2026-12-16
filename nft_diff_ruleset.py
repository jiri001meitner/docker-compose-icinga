"""Celá sada pravidel nft_diff: rozbor a deklarativní rozdíl proti základu."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from nft_diff_model import Chain, Table, _find_matching_brace, _parse_table_body_into
from nft_diff_text import strip_comments


@dataclass
class Ruleset:
    """Parsed nftables config: ordered tables with their chains."""
    tables_in_order: list[tuple[str, str]] = field(default_factory=list)
    tables: dict[tuple[str, str], Table] = field(default_factory=dict)

    @staticmethod
    def parse(text: str) -> Ruleset:
        """Parse nftables declarative syntax into a Ruleset."""
        ruleset = Ruleset()
        clean = strip_comments(text)
        idx, total = 0, len(clean)
        while True:
            match = re.search(
                r"(^[ \t]*)table\s+(\S+)\s+(\S+)\s*\{",
                clean[idx:],
                flags=re.MULTILINE,
            )
            if not match:
                break
            indent, fam, tname = match.group(1), match.group(2), match.group(3)
            brace_start = idx + match.end() - 1
            brace_end = _find_matching_brace(clean, brace_start)
            body = clean[brace_start + 1 : brace_end]
            table = Table(family=fam, name=tname, indent=indent)
            _parse_table_body_into(body, table)
            for chain in table.chains.values():
                chain.finalize()
            ruleset.tables[table.key()] = table
            ruleset.tables_in_order.append(table.key())
            idx = brace_end + 1
            if idx >= total:
                break
        return ruleset

    def get_table(self, fam: str, name: str) -> Table | None:
        """Return table by (family, name) or None."""
        return self.tables.get((fam, name))

    def render_declarative_delta(self, base: Ruleset) -> str:
        """Render declarative diff: new tables/chains/rules compared to base."""
        output: list[str] = []
        for key in self.tables_in_order:
            fam, tname = key
            current = self.tables[key]
            base_tbl = base.get_table(fam, tname)
            to_render = _compute_chains_to_render(current, base_tbl)
            if not to_render:
                continue
            output.append(f"{current.indent}table {fam} {tname} {{")
            first = True
            for cname, chain, extras in to_render:
                if not first:
                    output.append("")
                first = False
                output.append(f"{chain.indent}chain {cname} {{")
                if extras is None:
                    output.extend(chain.header_lines)
                    if chain.blank_between_header_and_rules and chain.rules:
                        output.append("")
                    output.extend(chain.rules)
                else:
                    output.extend(extras)
                output.append(f"{chain.indent}}}")
            output.append(f"{current.indent}}}")
        return "\n".join(output) + ("\n" if output else "")


def _compute_chains_to_render(
    current: Table,
    base_tbl: Table | None,
) -> list[tuple[str, Chain, list[str] | None]]:
    """
    Decide which chains to render and whether to print full chain (None)
    or only extras (List[str]).
    """
    result: list[tuple[str, Chain, list[str] | None]] = []
    if base_tbl is None:
        for cname in current.chains_in_order:
            result.append((cname, current.chains[cname], None))
        return result
    for cname in current.chains_in_order:
        if cname not in base_tbl.chains:
            result.append((cname, current.chains[cname], None))
    for cname in current.chains_in_order:
        if cname in base_tbl.chains:
            chain = current.chains[cname]
            extras = chain.diff_rules_originals(base_tbl.chains[cname])
            if extras:
                result.append((cname, chain, extras))
    return result
