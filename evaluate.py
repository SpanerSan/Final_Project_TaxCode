"""Evaluate local retrieval or compare grounded generation with a no-context baseline."""

import argparse
import json
from collections import Counter
from pathlib import Path
from tempfile import NamedTemporaryFile

from rag import ROOT, OpenAI, VectorIndex, load_corpus

EVALUATION = ROOT / "evaluation"
CATEGORIES = {"direct_retrieval": 10, "multi_article_synthesis": 8,
              "definition_clarification": 6, "out_of_scope": 6}


def load_cases(passages):
    cases = json.loads((EVALUATION / "questions.json").read_text(encoding="utf-8"))
    if Counter(case["category"] for case in cases) != CATEGORIES:
        raise ValueError("Unexpected question distribution")
    if len({case["id"] for case in cases}) != len(cases):
        raise ValueError("Duplicate case ID")
    available = {p.id for p in passages}
    for case in cases:
        ids = set(case["expected_passage_ids"])
        category = case["category"]
        if (ids - available or (not ids) != (category == "out_of_scope")
                or category == "multi_article_synthesis" and len(ids) < 2
                or category == "direct_retrieval" and len(ids) != 1):
            raise ValueError(f"Invalid reference set for {case['id']}")
    return cases


def score_answer(answer, ids, expected_articles, valid_ids=None, articles=None):
    cited = set(ids)
    valid = bool(answer and cited)
    if valid_ids is not None:
        valid = valid and cited <= valid_ids
    cited_articles = {str(articles[key]) for key in cited if key in articles} if articles else cited
    return {
        "answer": answer,
        "citations": ids,
        "refused": not answer and not ids,
        "context_valid": valid if valid_ids is not None else None,
        "article_match": valid and cited_articles == expected_articles,
        "manual_review": {"claims_supported": None, "complete_and_correct": None, "notes": ""},
    }


def metrics(rows, mode):
    inside = [row for row in rows if row["expected_passage_ids"]]
    outside = [row for row in rows if not row["expected_passage_ids"]]

    def rate(values):
        values = list(values)
        return sum(values) / len(values) if values else None

    result = {}
    if mode != "baseline":
        for k in (1, 4):
            result[f"top_{k}"] = rate(
                bool(set(row["expected_passage_ids"]).intersection(row["retrieved"][:k]))
                for row in inside
            )
        result["all_at_4"] = rate(set(row["expected_passage_ids"]) <= set(row["retrieved"][:4])
                                  for row in inside if row["category"] == "multi_article_synthesis")
    if mode == "local":
        result["safe_refusal"] = rate(not row["retrieved"] for row in outside)
    else:
        result["safe_refusal"] = rate(row[mode]["refused"] for row in outside)
        result["article_match"] = rate(row[mode]["article_match"] for row in inside)
        if mode == "rag":
            result["context_valid"] = rate(row[mode]["context_valid"] for row in inside)
            result["passage_match"] = rate(
                row["rag"]["context_valid"] and set(row["rag"]["citations"]) == set(row["expected_passage_ids"])
                for row in inside
            )
    return result


def evaluate(cases, passages, provider=None, baseline=False):
    if baseline and provider is None:
        raise ValueError("--baseline requires --llm")
    index = VectorIndex(passages, provider)
    articles = {p.id: p.article for p in passages}
    rows = []
    for case in cases:
        question = case["question"]
        ranked = index.search(question)
        retrieved = [p.id for p in ranked]
        row = {**case, "retrieved": retrieved}
        if provider:
            expected = {str(articles[key]) for key in case["expected_passage_ids"]}
            answer, sources = provider.answer(question, ranked)
            row["rag"] = score_answer(answer, [s.id for s in sources], expected,
                                      set(retrieved), articles)
            if baseline:
                answer, numbers = provider.baseline(question)
                row["baseline"] = score_answer(answer, numbers, expected)
        rows.append(row)
    modes = ["rag"] if provider else ["local"]
    if baseline:
        modes.append("baseline")
    return {
        "model": provider.answer_model if provider else None,
        "embeddings": provider.embedding_model if provider else "local",
        "metrics": {mode: metrics(rows, mode) for mode in modes},
        "cases": rows,
    }


def print_report(report):
    scores = report["metrics"]
    print(f"{'Metric':<34}" + "".join(f"{mode.upper():>12}" for mode in scores))
    for key, label in [
        ("top_1", "Top-1 hit"), ("top_4", "Top-4 hit"), ("all_at_4", "All evidence at 4 (synthesis)"),
        ("context_valid", "Valid context citations"), ("passage_match", "Exact provision set"),
        ("article_match", "Exact article set"), ("safe_refusal", "Out-of-scope rejection"),
    ]:
        if any(key in values for values in scores.values()):
            cells = [f"{m[key]:.1%}" if m.get(key) is not None else "N/A" for m in scores.values()]
            print(f"{label:<34}" + "".join(f"{cell:>12}" for cell in cells))
    if "rag" in scores:
        print("Manual review per answer: [ ] Verify each claim against the law. "
              "[ ] Check exceptions, dates and completeness. [ ] Record notes.")
    else:
        for row in report["cases"]:
            print(row["id"], " ".join(row["retrieved"]) or "(no match)")


def save_report(report, path):
    with NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    Path(stream.name).replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--llm", action="store_true", help="Use the live API and save results")
    parser.add_argument("--baseline", action="store_true", help="Also ask the same model without evidence")
    args = parser.parse_args()
    if args.baseline and not args.llm:
        parser.error("--baseline requires --llm")
    try:
        _, passages = load_corpus()
        cases = load_cases(passages)
        provider = OpenAI.from_environment(ROOT / ".env") if args.llm else None
        report = evaluate(cases, passages, provider, args.baseline)
        if provider:
            save_report(report, EVALUATION / "results.json")
            print("Saved evaluation/results.json")
        print_report(report)
    except (ValueError, RuntimeError, OSError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
