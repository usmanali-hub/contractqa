"""Extractive contract QA: answer is the cited clause text, or abstain."""
from __future__ import annotations

from dataclasses import dataclass, field

from .obligations import Obligation, extract_obligations
from .parse import Clause, cross_references, parse_contract
from .retrieval import BM25


@dataclass(frozen=True)
class Hit:
    clause: Clause
    score: float
    coverage: float


@dataclass(frozen=True)
class Answer:
    question: str
    abstained: bool
    hits: tuple[Hit, ...] = ()
    reason: str = ""
    related: tuple[Clause, ...] = field(default_factory=tuple)

    @property
    def citation(self) -> str | None:
        return None if self.abstained or not self.hits else self.hits[0].clause.citation

    def render(self) -> str:
        if self.abstained:
            return f"No answer: {self.reason}"
        lines = []
        for hit in self.hits:
            c = hit.clause
            lines.append(f"[{c.citation} — {c.heading}] {c.text} "
                         f"(score {hit.score:.2f}, coverage {hit.coverage:.0%})")
        for clause in self.related:
            lines.append(f"[cross-referenced: {clause.citation} — "
                         f"{clause.heading}] {clause.text}")
        return "\n".join(lines)


class ContractQA:
    """BM25 over clauses from one or more contracts, with abstention."""

    def __init__(self, clauses: list[Clause], min_score: float = 1.5,
                 min_coverage: float = 0.35):
        if not clauses:
            raise ValueError("no clauses to index")
        self.clauses = list(clauses)
        self.min_score = min_score
        self.min_coverage = min_coverage
        # Heading terms indexed twice: headings are dense topic labels.
        self.index = BM25([f"{c.heading} {c.heading} {c.text}"
                           for c in self.clauses])

    @classmethod
    def from_texts(cls, texts: dict[str, str], **kwargs) -> "ContractQA":
        clauses: list[Clause] = []
        for doc, text in texts.items():
            clauses.extend(parse_contract(text, doc))
        return cls(clauses, **kwargs)

    def search(self, question: str, top_k: int = 3) -> list[Hit]:
        return [Hit(self.clauses[i], score, self.index.coverage(question, i))
                for i, score in self.index.rank(question, top_k)]

    def ask(self, question: str, top_k: int = 3) -> Answer:
        hits = self.search(question, top_k)
        if not hits or hits[0].score <= 0:
            return Answer(question, True, reason="no clause shares any "
                          "content word with the question")
        top = hits[0]
        if top.score < self.min_score or top.coverage < self.min_coverage:
            return Answer(
                question, True,
                reason=(f"best clause {top.clause.citation} is too weak "
                        f"(score {top.score:.2f} < {self.min_score} or "
                        f"coverage {top.coverage:.0%} < {self.min_coverage:.0%})"))
        kept = tuple(h for h in hits if h.score >= self.min_score
                     and h.coverage >= self.min_coverage)
        related = []
        by_key = {(c.doc, c.number): c for c in self.clauses}
        for ref in cross_references(top.clause):
            target = by_key.get((top.clause.doc, ref))
            if target is not None and target not in [h.clause for h in kept]:
                related.append(target)
        return Answer(question, False, kept, related=tuple(related))

    def obligations(self, party: str | None = None,
                    modal: str | None = None) -> list[Obligation]:
        return extract_obligations(self.clauses, party=party, modal=modal)
