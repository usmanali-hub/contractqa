"""Baselines the clause system must beat, kept deliberately naive."""
from __future__ import annotations

from .parse import Clause
from .retrieval import BM25, tokenize


def substring_search(clauses: list[Clause], question: str) -> Clause | None:
    """First clause (scan order) containing any question word as substring.

    No ranking, no abstention: this is Ctrl-F behaviour.
    """
    words = tokenize(question)
    for clause in clauses:
        haystack = clause.full_text.lower()
        if any(word in haystack for word in words):
            return clause
    return None


class WholeDocumentBM25:
    """BM25 over whole contracts: can name the document, never the clause."""

    def __init__(self, texts: dict[str, str]):
        self.docs = list(texts)
        self.index = BM25(list(texts.values()))

    def search(self, question: str) -> str | None:
        ranked = self.index.rank(question, top_k=1)
        if not ranked or ranked[0][1] <= 0:
            return None
        return self.docs[ranked[0][0]]
