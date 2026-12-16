import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from evaluate import evaluate, load_cases, metrics, save_report
from rag import ROOT, OpenAI, VectorIndex, load_corpus


def response(answer, ids):
    return {
        "status": "completed",
        "output": [{"type": "message", "content": [{
            "type": "output_text",
            "text": json.dumps({"answer": answer, "source_ids": ids}),
        }]}],
    }


class CorpusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, cls.passages = load_corpus()
        cls.index = VectorIndex(cls.passages)

    def test_schema_and_legacy_pages(self):
        self.assertEqual(len(self.passages), len({p.id for p in self.passages}))
        vat = [p for p in self.passages if p.id.startswith("vat-")]
        self.assertEqual(len(vat), 9)
        rate = next(p for p in vat if p.id == "vat-503-1")
        self.assertEqual(rate.citation, "Ст. 503, п. 1")
        self.assertTrue(rate.url.endswith("#page=698"))
        for p in self.passages:
            self.assertIn("K2500000214#z", p.source_url)
            self.assertGreater(p.pdf_page, 0)

    def test_new_files_and_duplicate_ids(self):
        row = vars(self.passages[0])
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            for name in ["one", "two"]:
                (directory / f"{name}.json").write_text(json.dumps([{**row, "id": name}]))
            self.assertEqual([p.id for p in load_corpus(directory)[1]], ["one", "two"])
            (directory / "other.json").write_text(json.dumps([{**row, "id": "two"}]))
            with self.assertRaisesRegex(ValueError, "duplicate ID"):
                load_corpus(directory)

    def test_topics(self):
        for question, expected in [
            ("Базовая ставка НДС", "vat-503-1"),
            ("Налоговый период по КПН", "cit-358-1"),
            ("Базовый налоговый вычет по ИПН", "pit-403"),
            ("Срок подачи упрощенной декларации", "snr-727-1"),
            ("Коэффициенты для пени за просрочку", "admin-5-2"),
        ]:
            with self.subTest(question=question):
                self.assertEqual(self.index.search(question)[0].id, expected)

    def test_scope(self):
        for question in ["", "НДС в Германии", "Как оформить отпуск?", "Раздел имущества супругов"]:
            self.assertEqual(self.index.search(question), [])

    def test_dataset(self):
        cases = load_cases(self.passages)
        self.assertEqual(len(cases), 30)
        for case in cases:
            self.assertTrue(case["reference_answer"])
            if case["category"] == "out_of_scope":
                self.assertEqual(self.index.search(case["question"]), [])


class ProviderTests(unittest.TestCase):
    def setUp(self):
        self.provider = OpenAI("unused", "embedding-test", "generation-test")
        self.rate = next(p for p in load_corpus()[1] if p.id == "vat-503-1")

    def test_low_similarity(self):
        with patch.object(self.provider, "embed", side_effect=[[[1, 0]], [[0, 1]]]):
            index = VectorIndex([self.rate], self.provider)
            self.assertEqual(index.search("Какая ставка ИПН?"), [])

    def test_unsupported_or_invented_source(self):
        for ids in [[], ["vat-503-1", "cit-358-1"], ["invented"]]:
            with patch.object(self.provider, "post", return_value=response("Answer", ids)):
                self.assertEqual(self.provider.answer("НДС", [self.rate]), ("", []))
        with patch.object(self.provider, "post") as post:
            self.assertEqual(self.provider.answer("НДС", []), ("", []))
            post.assert_not_called()

    def test_both_modes_and_report(self):
        requests = []

        def fake_post(endpoint, payload):
            if endpoint == "embeddings":
                return {"data": [{"index": 0, "embedding": [1.0, 0.0]}]}
            inputs = json.loads(payload["input"])
            requests.append((payload["model"], inputs))
            if "sources" in inputs:
                self.assertEqual(inputs["sources"][0]["text"], self.rate.text)
                return response("16%", [self.rate.id])
            if "НДС" in inputs["question"]:
                return response("16%", ["999"])
            return response("", [])

        cases = load_cases(load_corpus()[1])
        with patch.object(self.provider, "post", side_effect=fake_post):
            report = evaluate([cases[0], cases[-1]], [self.rate], self.provider, True)
        self.assertEqual(len(requests), 3)
        self.assertEqual({model for model, _ in requests}, {"generation-test"})
        self.assertEqual(requests[1][1], {"question": cases[0]["question"]})
        self.assertEqual(report["metrics"]["rag"]["context_valid"], 1)
        self.assertEqual(report["metrics"]["baseline"]["article_match"], 0)
        self.assertEqual(report["metrics"]["baseline"]["safe_refusal"], 1)
        self.assertNotIn("top_1", report["metrics"]["baseline"])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "results.json"
            save_report(report, path)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), report)

    def test_hit_and_full_coverage_differ(self):
        rows = [{"category": "multi_article_synthesis", "expected_passage_ids": ["a", "b"],
                 "retrieved": ["x", "b"]},
                {"category": "out_of_scope", "expected_passage_ids": [], "retrieved": ["a"]}]
        self.assertEqual(metrics(rows, "local"),
                         {"top_1": 0, "top_4": 1, "all_at_4": 0, "safe_refusal": 0})


if __name__ == "__main__":
    unittest.main()
