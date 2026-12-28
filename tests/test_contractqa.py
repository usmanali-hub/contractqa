import io
import unittest
from contextlib import redirect_stdout

from contractqa import BM25, ContractQA, cross_references, parse_contract, tokenize
from contractqa.baselines import WholeDocumentBM25, substring_search
from contractqa.benchmark import run_benchmark
from contractqa.cli import main
from contractqa.obligations import extract_obligations
from contractqa.synthetic import CONTRACTS, QUESTIONS

SAMPLE = """\
Agreement between the Supplier and the Client.

1.1 Fees
The Client shall pay fees monthly. The Supplier may suspend access if
payment is late.

1.2 Termination. Either party may terminate on thirty days notice,
subject to clause 1.1.

Section 2.1 Confidentiality
Each party must keep secrets confidential.
"""


class TestParse(unittest.TestCase):
    def setUp(self):
        self.clauses = parse_contract(SAMPLE, "sample")

    def test_clause_count(self):
        self.assertEqual(len(self.clauses), 3)

    def test_numbers(self):
        self.assertEqual([c.number for c in self.clauses], ["1.1", "1.2", "2.1"])

    def test_heading(self):
        self.assertEqual(self.clauses[0].heading, "Fees")

    def test_inline_heading_body(self):
        self.assertIn("thirty days notice", self.clauses[1].text)

    def test_section_prefix(self):
        self.assertEqual(self.clauses[2].heading, "Confidentiality")

    def test_preamble_dropped(self):
        self.assertNotIn("Agreement between", " ".join(c.text for c in self.clauses))

    def test_multiline_body_joined(self):
        self.assertIn("suspend access if payment is late", self.clauses[0].text)

    def test_citation_format(self):
        self.assertEqual(self.clauses[0].citation, "sample clause 1.1")

    def test_duplicate_number_raises(self):
        with self.assertRaises(ValueError):
            parse_contract("1.1 Alpha\nx body.\n\n1.1 Beta\ny body.\n", "d")

    def test_empty_text(self):
        self.assertEqual(parse_contract("", "d"), [])

    def test_no_numbered_clauses(self):
        self.assertEqual(parse_contract("Just prose.\nMore prose.", "d"), [])

    def test_cross_references(self):
        self.assertEqual(cross_references(self.clauses[1]), ["1.1"])

    def test_cross_references_none(self):
        self.assertEqual(cross_references(self.clauses[0]), [])

    def test_synthetic_clause_count(self):
        total = sum(len(parse_contract(t, d)) for d, t in CONTRACTS.items())
        self.assertEqual(total, 45)


class TestTokenizeBM25(unittest.TestCase):
    def test_lowercase_and_stopwords(self):
        self.assertEqual(tokenize("The Client SHALL pay"), ["client", "pay"])

    def test_plural_stem(self):
        self.assertIn("fee", tokenize("fees"))

    def test_ies_stem(self):
        self.assertIn("party", tokenize("parties"))

    def test_ss_not_stemmed(self):
        self.assertIn("business", tokenize("business"))

    def test_numbers_kept(self):
        self.assertIn("30", tokenize("within 30 days"))

    def test_bm25_ranks_relevant_first(self):
        index = BM25(["rent payment monthly", "confidentiality secrets duty"])
        self.assertEqual(index.rank("monthly rent")[0][0], 0)

    def test_bm25_zero_for_no_overlap(self):
        index = BM25(["rent payment"])
        self.assertEqual(index.scores("zebra giraffe"), [0.0])

    def test_bm25_rare_term_beats_common(self):
        index = BM25(["payment payment payment rent", "payment deposit"])
        self.assertEqual(index.rank("deposit")[0][0], 1)

    def test_coverage_full(self):
        self.assertEqual(BM25(["rent monthly"]).coverage("rent monthly", 0), 1.0)

    def test_coverage_partial(self):
        self.assertAlmostEqual(BM25(["rent"]).coverage("rent deposit", 0), 0.5)

    def test_coverage_empty_query(self):
        self.assertEqual(BM25(["rent"]).coverage("the and", 0), 0.0)


class TestQA(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qa = ContractQA.from_texts(CONTRACTS)

    def test_direct_question_citation(self):
        a = self.qa.ask("How many days notice to terminate for convenience?")
        self.assertFalse(a.abstained)
        self.assertEqual(a.citation, "saas clause 3.1")

    def test_answer_text_is_clause_text(self):
        a = self.qa.ask("What interest rate applies to an overdue invoice?")
        self.assertIn("one percent per month", a.render())

    def test_unanswerable_abstains(self):
        a = self.qa.ask("What is the Supplier share price and stock ticker?")
        self.assertTrue(a.abstained)
        self.assertIsNone(a.citation)

    def test_no_overlap_abstains_with_reason(self):
        a = self.qa.ask("zebra giraffe volcano")
        self.assertTrue(a.abstained)
        self.assertIn("no clause", a.reason)

    def test_weak_coverage_abstains(self):
        a = self.qa.ask("How do we get our records out when the software deal ends?")
        self.assertTrue(a.abstained)

    def test_cross_reference_attached(self):
        a = self.qa.ask("How long is Client data available for export after termination?")
        self.assertFalse(a.abstained)
        self.assertIn("3.4", [c.number for c in a.related] +
                      [h.clause.number for h in a.hits])

    def test_search_top_k(self):
        self.assertEqual(len(self.qa.search("termination notice", top_k=2)), 2)

    def test_search_scores_descending(self):
        hits = self.qa.search("termination notice days")
        scores = [h.score for h in hits]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_empty_index_raises(self):
        with self.assertRaises(ValueError):
            ContractQA([])

    def test_thresholds_configurable(self):
        strict = ContractQA.from_texts(CONTRACTS, min_coverage=0.99)
        self.assertTrue(strict.ask("termination notice convenience days extra").abstained)

    def test_render_abstention(self):
        self.assertTrue(self.qa.ask("zebra giraffe").render().startswith("No answer"))


class TestObligations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qa = ContractQA.from_texts(CONTRACTS)
        cls.obs = cls.qa.obligations()

    def test_obligations_found(self):
        self.assertGreater(len(self.obs), 30)

    def test_modals_only(self):
        self.assertTrue(all(o.modal in ("shall", "must", "may") for o in self.obs))

    def test_may_is_permission(self):
        self.assertTrue(all(o.strength == "permission"
                            for o in self.obs if o.modal == "may"))

    def test_shall_is_duty(self):
        self.assertTrue(all(o.strength == "duty"
                            for o in self.obs if o.modal == "shall"))

    def test_party_filter(self):
        tenant = self.qa.obligations(party="Tenant")
        self.assertTrue(tenant)
        self.assertTrue(all("Tenant" in o.party for o in tenant))

    def test_modal_filter(self):
        mays = self.qa.obligations(modal="may")
        self.assertTrue(all(o.modal == "may" for o in mays))

    def test_negation_preserved_in_sentence(self):
        neg = [o for o in self.obs if "shall not" in o.sentence]
        self.assertTrue(neg)

    def test_citation_on_obligation(self):
        self.assertIn("clause", self.obs[0].citation)

    def test_no_party_no_obligation(self):
        clauses = parse_contract("1.1 X\nIt shall rain tomorrow.\n", "d")
        self.assertEqual(extract_obligations(clauses), [])

    def test_pronoun_party_missed(self):
        clauses = parse_contract("1.1 X\nThey must deliver the goods.\n", "d")
        self.assertEqual(extract_obligations(clauses), [])


class TestBaselinesBenchmarkCLI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.clauses = [c for d, t in CONTRACTS.items()
                       for c in parse_contract(t, d)]
        cls.report = run_benchmark()

    def test_substring_returns_first_match(self):
        hit = substring_search(self.clauses, "invoice payment")
        self.assertEqual(hit.doc, "saas")

    def test_substring_no_match(self):
        self.assertIsNone(substring_search(self.clauses, "zebra giraffe"))

    def test_whole_doc_names_document(self):
        whole = WholeDocumentBM25(CONTRACTS)
        self.assertEqual(whole.search("rent deposit landlord premises"), "lease")

    def test_whole_doc_no_overlap(self):
        whole = WholeDocumentBM25(CONTRACTS)
        self.assertIsNone(whole.search("zebra giraffe volcano"))

    def test_question_set_size(self):
        self.assertGreaterEqual(len(QUESTIONS), 40)
        self.assertEqual(sum(1 for q in QUESTIONS if q.doc is None), 8)

    def test_benchmark_rows(self):
        self.assertEqual(len(self.report.rows), 3)

    def test_benchmark_beats_substring(self):
        ours, sub, _ = self.report.rows
        self.assertGreater(ours.answer_accuracy, sub.answer_accuracy)

    def test_benchmark_abstention(self):
        self.assertEqual(self.report.rows[0].abstention_unanswerable, 1.0)

    def test_benchmark_whole_doc_no_citation(self):
        self.assertIsNone(self.report.rows[2].citation_accuracy)

    def test_benchmark_render_has_table(self):
        self.assertIn("| System |", self.report.render())

    def test_cli_ask(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(main(["--ask", "rent deposit returned when"]), 0)
        self.assertIn("clause", buf.getvalue())

    def test_cli_benchmark(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(main(["--benchmark"]), 0)
        self.assertIn("contractqa", buf.getvalue())

    def test_cli_obligations(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(main(["--obligations", "--party", "Landlord"]), 0)
        self.assertIn("Landlord", buf.getvalue())

    def test_cli_missing_file(self):
        self.assertEqual(main(["/nonexistent/nope.txt", "--ask", "x"]), 2)

    def test_cli_summary(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(main([]), 0)
        self.assertIn("45 clauses", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
