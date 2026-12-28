"""Parse plain-text contracts into numbered clauses."""
from __future__ import annotations

import re
from dataclasses import dataclass

_HEADING = re.compile(
    r"^\s*(?:Section|Clause|Article)?\s*(\d+(?:\.\d+)*)\.?\s+"
    r"([A-Z][A-Za-z0-9 ,\-/&'()]{2,80})\s*$"
)
_INLINE = re.compile(
    r"^\s*(?:Section|Clause|Article)?\s*(\d+(?:\.\d+)*)\.?\s+"
    r"([A-Z][A-Za-z0-9 ,\-/&'()]{2,60}?)[.:]\s+(.+)$"
)


@dataclass(frozen=True)
class Clause:
    doc: str
    number: str
    heading: str
    text: str

    @property
    def citation(self) -> str:
        return f"{self.doc} clause {self.number}"

    @property
    def full_text(self) -> str:
        return f"{self.heading}. {self.text}"


def parse_contract(text: str, doc: str = "contract") -> list[Clause]:
    """Split *text* on numbered headings such as ``2.3 Termination``.

    A heading may stand on its own line (body follows) or be inline:
    ``2.3 Termination. Either party may ...``. Text before the first
    numbered clause (title, preamble, parties) is not a clause and is
    dropped. Duplicate clause numbers within one document raise
    ValueError, because a citation to them would be ambiguous.
    """
    clauses: list[Clause] = []
    seen: set[str] = set()
    current: tuple[str, str] | None = None
    body: list[str] = []

    def flush() -> None:
        if current is None:
            return
        number, heading = current
        if number in seen:
            raise ValueError(f"duplicate clause {number} in {doc}")
        seen.add(number)
        clauses.append(Clause(doc, number, heading.strip(),
                              " ".join(body).strip()))

    for raw in text.splitlines():
        line = raw.strip()
        m = _HEADING.match(line)
        inline = None if m else _INLINE.match(line)
        if m or inline:
            flush()
            match = m or inline
            assert match is not None
            current = (match.group(1), match.group(2))
            body = [inline.group(3).strip()] if inline else []
        elif current is not None and line:
            body.append(line)
    flush()
    return clauses


def cross_references(clause: Clause) -> list[str]:
    """Clause numbers this clause points at, e.g. 'subject to clause 4.2'."""
    return re.findall(r"(?:clause|section|article)\s+(\d+(?:\.\d+)*)",
                      clause.text, flags=re.IGNORECASE)
