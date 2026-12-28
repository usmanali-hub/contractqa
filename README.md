# contractqa

Contract questions with clause citations: ask a question, get the exact clause that answers it cited as `doc clause N` — or an explicit abstention when the evidence is weak. Python standard library only.

## How it works

1. **Parse into clauses** (`contractqa/parse.py`) — plain-text contracts are split on numbered headings (`2.3 Termination`, `Section 4.1 Liability`, inline `3.1 Term. Body...`). Preamble before the first clause is dropped; duplicate clause numbers in one document raise an error, because a citation to them would be ambiguous. Cross-references (`subject to clause 3.4`) are detected and the referenced clause is attached to the answer.
2. **Retrieve** (`contractqa/retrieval.py`) — hand-written Okapi BM25 (k1=1.5, b=0.75) over clauses, heading terms indexed twice. Stopword removal and a crude trailing-`s`/`ies` stem; no embeddings.
3. **Answer extractively** (`contractqa/qa.py`) — the answer is the top clause text itself under its citation. No generation, so nothing in the answer can state more than the cited clause does.
4. **Abstain** — if the best clause scores below `min_score` (default 1.5) or covers less than `min_coverage` (default 0.35) of the question's distinct terms, the system refuses and says why, with the weak clause and thresholds named.
5. **Obligations** (`contractqa/obligations.py`) — secondary feature: every sentence with `shall`/`must` (duty) or `may` (permission) and a recognised party before the modal, listed with its clause citation, filterable by party and modal. Negation (`shall not`) is preserved in the sentence text.

## Results

Labelled evaluation on synthetic contracts written in code (`contractqa/synthetic.py`): 4 contracts (SaaS, consulting, office lease, NDA), 45 clauses, 48 answerable questions with a gold doc+clause (44 direct, 4 deliberate paraphrases with little shared vocabulary) plus 8 unanswerable questions. Vocabulary overlaps across contracts (payment, termination, notice, liability, confidentiality appear in several) so first-match search fails by construction. 43 obligations are extracted from the set.

Definitions, kept strict: **answer accuracy** = answered AND top citation is the gold clause, over all 48 answerable questions (an abstention counts as wrong); **citation accuracy** = gold clause among questions actually answered; **false abstention** = answerable questions refused.

| System | Answer acc. | Citation acc. (answered) | Doc acc. | Abstains on unanswerable | False abstention | ms/query |
|---|---|---|---|---|---|---|
| **contractqa (clause BM25 + abstention)** | **89.6%** (43/48) | **97.7%** (43/44) | 91.7% (44/48) | **100.0%** (8/8) | 8.3% (4/48) | ~0.09 |
| substring first-match (Ctrl-F) | 10.4% (5/48) | 10.4% | 39.6% (19/48) | never | n/a | ~0.03 |
| whole-document BM25 | 0.0% (no clause to cite) | n/a (no clause) | **95.8%** (46/48) | never | n/a | ~0.01 |

Reading the numbers honestly:

- The contracts and questions are synthetic and self-authored alongside the system. 89.6% means the pipeline (parse → rank → cite → abstain) is wired correctly, **not** that accuracy on real contracts will be 89.6%. Real contracts are longer, nest definitions, and bury answers in cross-references.
- All 4 paraphrase questions are refused ("How long must secrets stay secret after they are shared?" → NDA clause 3.1): that is the lexical-retrieval ceiling, and refusal is the honest version of the failure — it says "not enough evidence" instead of citing a wrong clause. The 8.3% false-abstention rate is exactly those 4 paraphrases.
- One direct question is miscited: "What deliverable must the Consultant produce at the end?" cites consulting clause 1.3 (monthly invoice listing deliverables) instead of 1.1 (architecture report) — the word "deliverable" is denser in the wrong clause.
- Whole-document BM25 actually names the right *document* more often (95.8% vs 91.7%, because the 4 refused paraphrases still rank their document first when nothing gates the answer), but it structurally cannot cite a clause, which is the unit a contract reader needs. Substring search's 10.4% is what scan order gets when vocabulary overlaps, and it never abstains, so every unanswerable question gets a confident wrong clause.
- Latencies are one machine, order-of-magnitude only; at 45 clauses everything is sub-millisecond and the comparison that matters is accuracy/citation/abstention, not speed.

Reproduce: `python3 -m contractqa.benchmark` (prints this table and every miss).

## Failure modes

- **Paraphrase misses.** BM25 matches words, not meaning; questions that avoid the contract's vocabulary are refused (all 4 in the labelled set). A production version would add dense retrieval behind the same clause/citation interface.
- **Cross-reference clauses.** When the answer is split across clauses ("subject to clause 3.4"), the referenced clause is attached, but only one hop deep, and only from the top hit. Chains of references, and definitions clauses that change the meaning of a term elsewhere, are not resolved.
- **Extractive only.** Answers are clause text, not explanations. "What is the total exposure if X and Y both happen?" gets the nearest clauses, not a combined answer. No legal interpretation is attempted or implied.
- **Obligation extraction is pattern-based.** Parties must match a built-in list (Supplier, Client, Tenant, …) and appear before the modal in the same sentence. Pronoun parties ("They must deliver"), defined terms with unusual names, and obligations split across sentences are missed. `shall not` is reported as modal `shall` with the negation visible in the sentence — read the sentence.
- **Parser assumptions.** Numbered headings in the forms above only. Unnumbered contracts, lettered sub-clauses `(a)/(b)`, schedules/annexes, and tables are not parsed into citable units. No PDF, no OCR, no scanned documents.
- **Thresholds tuned on the synthetic set.** `min_score`/`min_coverage` are exposed parameters for that reason; a different corpus needs them re-checked.
- **Linear-scan BM25.** Fine at contract scale; posting lists would be needed well before 100k clauses.

## Design decisions

- **Clause as the chunk.** Finer chunks (sentences) lose the heading and context; coarser chunks (whole documents) rank fine but cite uselessly, as the baseline shows. The clause is the unit contract readers already cite.
- **Abstention as a first-class output.** For contract questions a confident wrong clause is worse than a refusal, so weak evidence produces an explicit abstention naming the best clause found and the thresholds it failed.
- **Paraphrase and unanswerable questions in the labelled set.** A benchmark where every question shares vocabulary with its answer measures tokenization, not retrieval. Including questions the system is expected to miss keeps the headline number honest.
- **Standard library only.** Hand-written BM25 and regex parsing; nothing to install or audit. The cost is the lexical ceiling above.

## How to run

Requires Python 3.10+. No dependencies to install.

```bash
# Ask the built-in synthetic set
python3 -m contractqa --ask "How many days notice to terminate for convenience?"

# Ask your own contract text files (doc name = file stem)
python3 -m contractqa examples/sample-saas-contract.txt --ask "What interest applies to a late invoice?"

# Obligations, optionally filtered
python3 -m contractqa --obligations --party Tenant --modal shall

# Labelled evaluation vs baselines
python3 -m contractqa.benchmark

# Tests (61)
python3 -m unittest discover -s tests
```

As a library:

```python
from contractqa import ContractQA

qa = ContractQA.from_texts({"lease": open("lease.txt").read()})
answer = qa.ask("When is the deposit returned?")
print(answer.render())          # cited clause text, or the abstention reason
print(qa.obligations(party="Tenant"))
```

## Limits

Synthetic benchmark data, plain text in, extractive answers only, English modal verbs only. This is a retrieval-and-citation tool, not legal advice and not a contract review product.
