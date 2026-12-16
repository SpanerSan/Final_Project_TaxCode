# Reflection on building Tax Code Assistant

## What the team decided

We chose a problem where the user should be able to check the answer. An accountant asking about a deadline needs to see which rule applies, who it covers and where to read the exceptions. Our proposal therefore specified retrieval over the Kazakhstan Tax Code, article citations and an evaluation on thirty questions. We divided the work between the legal corpus and retrieval on one side, and the terminal interface, evaluation and documentation on the other.

The first manual check was small. Nadir ran the terminal search on a Mac and got Article 503, paragraph 1 for the basic VAT rate. The output contained the statutory wording. Running the live option then produced HTTP 429 on the embeddings request. The API account showed a zero balance. That experience changed what we considered evidence of a working system. At that stage, we had seen a successful local lookup and an unsuccessful attempt to reach the generation stage; we later completed the full live evaluation once API credits were added.

## What we delegated

Codex worked with the repository files, extracted selected statutory passages, implemented both vector searches, connected the answer model and wrote the evaluation and tests. It also drafted the reference answers and this reflection. Our release instructions defined the four new subject areas, the number of cases in each category, and the requirement to compare the same model with and without retrieval. The agent checked the official Russian text and PDF locations while building the corpus. The evaluation workflow also requires independent team review of the excerpts and references, recording human judgments on live answers in `evaluation/results.json`.

A useful example is the question about workers under two special regimes. The self-employed provision expressly excludes hired labor. The simplified declaration provision lists its own eligibility rules. A short answer that transfers a restriction from one regime to the other would be misleading. The evaluation asks for both passages, and the manual review needs to check that the answer assigns each condition to the right regime.

## Where the agent needed correction

During the checkpoint, the extraction script used line ranges from a PDF. One range included the end of the preceding provision and another stopped in the middle of a sentence. Printing the start and end of each passage exposed the problem. We retained that example in the decision log. During release preparation a second issue surfaced. The PDF reader numbers pages from one, while the checkpoint links used offsets starting at zero. A citation could display the right article and send the user to the preceding page. The adapter now corrects that offset and the tests check a known link.

The local search also returned VAT material for a question about inheriting an apartment. The Russian words for apartment and quarter share their first four letters. The search gave that short prefix too much influence. The agent changed the prefix length and added scope and vocabulary checks. A similar problem arose when a question about prison time matched a filing deadline through the word for a time limit. These examples showed how a plausible similarity score can hide a poor match.

## What the results establish

The local run found an expected passage first for all 24 in-scope questions and rejected six unrelated requests. We used those same questions while improving topic labels and search behavior. That makes the scores useful for catching regressions. A fresh set of questions written by someone unfamiliar with the search vocabulary would give a better estimate of performance on new requests.

We also learned to distinguish finding one source from finding enough evidence. A question about the filing and payment dates can earn a top-one hit even when the answer needs two articles. The evaluation now checks full coverage for synthesis questions. Mocked responses test the request structure and rejection of invented citations. We subsequently executed the full 30-question live evaluation comparing our RAG pipeline (`gpt-4.1-mini` + `text-embedding-3-small`) against a no-context baseline: RAG achieved 100.0% Top-4 retrieval (24/24), 100.0% valid context citations (24/24), 62.5% exact article set match (15/24), and 100.0% safe refusal on out-of-scope queries (6/6), whereas the baseline achieved 0.0% exact article set match (0/24) and only 50.0% out-of-scope refusal (3/6). Manual legal scoring in `evaluation/results.json` verifies whether each answer preserves statutory qualifications and whether cited passages support every claim.

## Tool choice and next iteration

Our proposal selected paid Codex. Working directly in the repository let the agent inspect the loader, change the test data and run the same terminal commands together. This reduced the work of copying changes between a chat and several files. We did not benchmark free agents or measure a cost advantage. A free tool with repository access and enough capacity to run the same checks could also fit this task. API spending for the product is a separate consideration.

For another iteration we would write the scoring rubric first, reserve unseen questions and assign an independent reviewer to each topic. We would add a rule to AGENTS.md requiring a page check and a record of omitted clauses before accepting a new passage. To manage session context we would keep short logs of the failing example, the change and the verification command. We would also save reviewed results separately so that a later experiment could be compared with an earlier run without repeating paid requests.

## Final Integration & Verification (Rashid Mukashev)

- Merged the expanded 39-passage Tax Code corpus, 30-question benchmark, and unit test suite into `main`.
- Identified and fixed a Windows `cp1251` encoding issue in `tests/test_rag.py` by explicitly enforcing `encoding="utf-8"`, bringing the local test suite to 9/9 passing tests.
- Verified retrieval and full LLM vs. baseline evaluation (`python evaluate.py --llm --baseline`) and updated `README.md` with final metrics.
