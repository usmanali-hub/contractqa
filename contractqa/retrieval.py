"""Hand-written Okapi BM25 over clauses (standard library only)."""
from __future__ import annotations

import math
import re
from collections import Counter

STOPWORDS = frozenset(
    "a an the and or of to in on for with by at from as is are be shall "
    "must may will this that it its any all each either neither under "
    "what when how who whom which does do can if".split()
)
_TOKEN = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    """Lowercase word tokens, stopwords removed, crude trailing-s stem."""
    out = []
    for tok in _TOKEN.findall(text.lower()):
        if tok in STOPWORDS:
            continue
        if len(tok) > 3 and tok.endswith("ies"):
            tok = tok[:-3] + "y"
        elif len(tok) > 3 and tok.endswith("s") and not tok.endswith("ss"):
            tok = tok[:-1]
        out.append(tok)
    return out


class BM25:
    """BM25 (k1=1.5, b=0.75) with a linear scan; fine at contract scale."""

    def __init__(self, documents: list[str], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.docs = [Counter(tokenize(d)) for d in documents]
        self.lengths = [sum(c.values()) for c in self.docs]
        self.avg_len = (sum(self.lengths) / len(self.lengths)) if self.docs else 0.0
        df: Counter[str] = Counter()
        for counter in self.docs:
            df.update(counter.keys())
        n = len(self.docs)
        self.idf = {
            term: math.log(1 + (n - count + 0.5) / (count + 0.5))
            for term, count in df.items()
        }

    def scores(self, query: str) -> list[float]:
        terms = tokenize(query)
        result = []
        for counter, length in zip(self.docs, self.lengths):
            score = 0.0
            norm = 1 - self.b + self.b * (length / self.avg_len if self.avg_len else 1)
            for term in terms:
                tf = counter.get(term, 0)
                if tf:
                    score += self.idf.get(term, 0.0) * tf * (self.k1 + 1) / (
                        tf + self.k1 * norm
                    )
            result.append(score)
        return result

    def rank(self, query: str, top_k: int = 5) -> list[tuple[int, float]]:
        scored = sorted(enumerate(self.scores(query)),
                        key=lambda pair: (-pair[1], pair[0]))
        return scored[:top_k]

    def coverage(self, query: str, doc_index: int) -> float:
        """Fraction of distinct query terms present in one document."""
        terms = set(tokenize(query))
        if not terms:
            return 0.0
        return len(terms & set(self.docs[doc_index])) / len(terms)
