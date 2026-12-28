"""Labelled evaluation vs substring and whole-document BM25 baselines.

Definitions (kept strict so the numbers cannot flatter the system):
- answer accuracy: answered AND top citation is the gold doc+clause,
  over all answerable questions (an abstention counts as wrong here).
- citation accuracy: gold doc+clause among questions actually answered.
- abstention: share of unanswerable questions refused; false abstention
  is the share of answerable questions refused.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

from .baselines import WholeDocumentBM25, substring_search
from .parse import parse_contract
from .qa import ContractQA
from .synthetic import CONTRACTS, QUESTIONS, Question


@dataclass
class Row:
    system: str
    answer_accuracy: float
    citation_accuracy: float | None
    doc_accuracy: float
    abstention_unanswerable: float | None
    false_abstention: float | None
    ms_per_query: float


@dataclass
class Report:
    rows: list[Row]
    misses: list[str] = field(default_factory=list)
    n_answerable: int = 0
    n_unanswerable: int = 0
    n_clauses: int = 0
    obligations: int = 0

    def render(self) -> str:
        lines = [
            f"Synthetic labelled set: {len(CONTRACTS)} contracts, "
            f"{self.n_clauses} clauses, {self.n_answerable} answerable + "
            f"{self.n_unanswerable} unanswerable questions "
            f"(self-authored; see README limits).",
            f"Obligations extracted from the set: {self.obligations}",
            "",
            "| System | Answer acc. | Citation acc. (answered) | "
            "Doc acc. | Abstains on unanswerable | False abstention | ms/query |",
            "|---|---|---|---|---|---|---|",
        ]
        for r in self.rows:
            cite = "n/a (no clause)" if r.citation_accuracy is None \
                else f"{r.citation_accuracy:.1%}"
            abst = "never" if r.abstention_unanswerable is None \
                else f"{r.abstention_unanswerable:.1%}"
            false = "n/a" if r.false_abstention is None \
                else f"{r.false_abstention:.1%}"
            lines.append(
                f"| {r.system} | {r.answer_accuracy:.1%} | {cite} | "
                f"{r.doc_accuracy:.1%} | {abst} | {false} | "
                f"{r.ms_per_query:.3f} |")
        if self.misses:
            lines += ["", "contractqa misses / refusals on answerable questions:"]
            lines += [f"- {m}" for m in self.misses]
        return "\n".join(lines)


def _pct(part: int, whole: int) -> float:
    return part / whole if whole else 0.0


def run_benchmark(questions: list[Question] = QUESTIONS) -> Report:
    clauses = [c for doc, text in CONTRACTS.items()
               for c in parse_contract(text, doc)]
    qa = ContractQA(clauses)
    whole = WholeDocumentBM25(CONTRACTS)
    answerable = [q for q in questions if q.doc is not None]
    unanswerable = [q for q in questions if q.doc is None]

    # contractqa
    start = time.perf_counter()
    answers = [qa.ask(q.text) for q in questions]
    ms = (time.perf_counter() - start) * 1000 / len(questions)
    correct = answered = doc_correct = false_abst = 0
    misses: list[str] = []
    for q, a in zip(answerable, answers[:len(answerable)]):
        if a.abstained:
            false_abst += 1
            misses.append(f"[{q.kind}] refused: {q.text!r} "
                          f"(gold {q.doc} clause {q.clause})")
            continue
        answered += 1
        top = a.hits[0].clause
        if top.doc == q.doc:
            doc_correct += 1
        if (top.doc, top.number) == (q.doc, q.clause):
            correct += 1
        else:
            misses.append(f"[{q.kind}] cited {top.citation}, gold "
                          f"{q.doc} clause {q.clause}: {q.text!r}")
    abst_un = sum(1 for a in answers[len(answerable):] if a.abstained)
    rows = [Row("contractqa (clause BM25 + abstention)",
                _pct(correct, len(answerable)), _pct(correct, answered),
                _pct(doc_correct, len(answerable)),
                _pct(abst_un, len(unanswerable)),
                _pct(false_abst, len(answerable)), ms)]

    # substring baseline
    start = time.perf_counter()
    sub = [substring_search(clauses, q.text) for q in questions]
    ms = (time.perf_counter() - start) * 1000 / len(questions)
    correct = sum(1 for q, c in zip(answerable, sub)
                  if c and (c.doc, c.number) == (q.doc, q.clause))
    doc_correct = sum(1 for q, c in zip(answerable, sub)
                      if c and c.doc == q.doc)
    rows.append(Row("substring first-match (Ctrl-F)", _pct(correct, len(answerable)),
                    _pct(correct, len(answerable)), _pct(doc_correct, len(answerable)),
                    None, None, ms))

    # whole-document BM25 baseline: document only, citation impossible
    start = time.perf_counter()
    docs = [whole.search(q.text) for q in questions]
    ms = (time.perf_counter() - start) * 1000 / len(questions)
    doc_correct = sum(1 for q, d in zip(answerable, docs) if d == q.doc)
    rows.append(Row("whole-document BM25", 0.0, None,
                    _pct(doc_correct, len(answerable)), None, None, ms))

    return Report(rows, misses, len(answerable), len(unanswerable),
                  len(clauses), len(qa.obligations()))


def main() -> None:
    print(run_benchmark().render())


if __name__ == "__main__":
    main()
