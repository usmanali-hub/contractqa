"""Obligation extraction: modal verb + party, per clause sentence."""
from __future__ import annotations

import re
from dataclasses import dataclass

from .parse import Clause

MODALS = ("shall", "must", "may")
# Party phrases recognised before a modal. Order matters: longer first.
_PARTY = re.compile(
    r"(neither party|each party|either party|both parties|"
    r"the disclosing party|the receiving party|"
    r"the supplier|the client|the consultant|the company|"
    r"the landlord|the tenant|the licensor|the licensee|"
    r"the contractor|the customer|the vendor|the buyer|the seller)",
    re.IGNORECASE,
)
_SENTENCE = re.compile(r"[^.!?]+[.!?]")


@dataclass(frozen=True)
class Obligation:
    doc: str
    clause: str
    party: str
    modal: str          # shall | must | may
    strength: str       # duty (shall/must) | permission (may)
    sentence: str

    @property
    def citation(self) -> str:
        return f"{self.doc} clause {self.clause}"


def extract_obligations(clauses: list[Clause],
                        party: str | None = None,
                        modal: str | None = None) -> list[Obligation]:
    """Every sentence with shall/must/may and a recognised party before it.

    Negation is preserved in the sentence text (``shall not``) but the
    modal is still reported as ``shall``; callers must read the sentence.
    Sentences whose party is a pronoun or an unlisted name are missed —
    that is a named failure mode, not silently patched over.
    """
    out: list[Obligation] = []
    for clause in clauses:
        for match in _SENTENCE.finditer(clause.text):
            sentence = match.group(0).strip()
            modal_match = re.search(r"\b(shall|must|may)\b", sentence,
                                    re.IGNORECASE)
            if not modal_match:
                continue
            party_match = _PARTY.search(sentence[:modal_match.start()])
            if not party_match:
                continue
            found_party = party_match.group(1).title()
            found_modal = modal_match.group(1).lower()
            if party and party.lower() not in found_party.lower():
                continue
            if modal and modal.lower() != found_modal:
                continue
            out.append(Obligation(
                doc=clause.doc, clause=clause.number, party=found_party,
                modal=found_modal,
                strength="permission" if found_modal == "may" else "duty",
                sentence=sentence,
            ))
    return out
