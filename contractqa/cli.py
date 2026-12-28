"""CLI: ask questions of contract files, list obligations, benchmark."""
from __future__ import annotations

import argparse
import pathlib
import sys

from .benchmark import run_benchmark
from .qa import ContractQA
from .synthetic import CONTRACTS


def _load(paths: list[str]) -> ContractQA:
    if not paths:
        return ContractQA.from_texts(CONTRACTS)
    texts = {}
    for path in paths:
        p = pathlib.Path(path)
        texts[p.stem] = p.read_text(encoding="utf-8")
    return ContractQA.from_texts(texts)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="contractqa", description=__doc__)
    parser.add_argument("files", nargs="*", help="contract .txt files "
                        "(default: built-in synthetic set)")
    parser.add_argument("--ask", metavar="QUESTION")
    parser.add_argument("--obligations", action="store_true",
                        help="list shall/must/may obligations with parties")
    parser.add_argument("--party", help="filter obligations by party")
    parser.add_argument("--modal", choices=["shall", "must", "may"])
    parser.add_argument("--benchmark", action="store_true")
    args = parser.parse_args(argv)

    if args.benchmark:
        print(run_benchmark().render())
        return 0
    try:
        qa = _load(args.files)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.ask:
        print(qa.ask(args.ask).render())
        return 0
    if args.obligations or args.party or args.modal:
        found = qa.obligations(party=args.party, modal=args.modal)
        for ob in found:
            print(f"[{ob.citation}] {ob.party} {ob.modal} "
                  f"({ob.strength}): {ob.sentence}")
        print(f"{len(found)} obligations")
        return 0
    docs = sorted({c.doc for c in qa.clauses})
    print(f"{len(qa.clauses)} clauses in {len(docs)} contract(s): "
          f"{', '.join(docs)}")
    print(f"{len(qa.obligations())} obligations extracted")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
