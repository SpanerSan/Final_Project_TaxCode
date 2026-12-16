# Tax Code Assistant

CSS4007 Artificial Intelligence, Narxoz University. Rashid Mukashev and Nadir Bairamov.

Search 39 Russian passages from five parts of Kazakhstan's Tax Code. Local mode prints an excerpt and links to the law. API mode generates a Russian answer and cites the retrieved provisions. Coverage is limited to the bundled snapshot.

## Setup

Use Python 3.11 or later. Run these commands in Terminal on macOS or Linux from the desired parent directory. For a downloaded ZIP, start inside the extracted directory at the virtual environment step.

```sh
git clone --branch v1.0 https://github.com/rashidmukashev-debug/Final_Project_TaxCode.git
cd Final_Project_TaxCode
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 main.py --search "Какая базовая ставка НДС?"
python3 evaluate.py
python3 -m unittest discover -s tests -v
```

The local commands work offline with an empty environment. On Windows use `.venv\Scripts\Activate.ps1` in PowerShell and run Python with `python`. Omit the question to enter interactive mode. Press Enter on an empty line to exit.

For live generation, copy `.env.example` to `.env` once and paste your own API key after `OPENAI_API_KEY=` in a local editor. An exported variable takes precedence. Keep the file private. Live evaluation uses paid API requests.

```sh
python3 main.py --llm "Когда надо подать упрощенную декларацию?"
python3 evaluate.py --llm --baseline
```

The live run sends the corpus and questions for embeddings. The default answer model is `gpt-4.1-mini`. The baseline gets the same questions and model with no retrieved text, reference answers or ID list. A completed run replaces `evaluation/results.json`. Copy reviewed results before rerunning. A local run only prints retrieval metrics. With HTTP 429 check the reported error code and API balance or rate limits.

## Data Sources, Libraries & Attribution

- [Әділет, Kazakhstan Tax Code No. 214-VIII of 18 July 2025](https://adilet.zan.kz/rus/docs/K2500000214) supplies the Russian legal text. Article anchors come from the [official HTML edition](https://old.adilet.zan.kz/rus/docs/K2500000214). Page links use the [government PDF](https://www.gov.kz/api/v1/public/assets/2026/6/15/8ec094fb07c909eda80931a562901431_original.5413202.pdf). Pages refer to the start of the excerpt. Selected clauses omit intervening material. Article 363 uses the HTML table in reading order.
- VAT 9, corporate income tax 7, individual income tax 7, special regimes 8, administration 8. The loader converts the original VAT format in memory. Each new record has id, article, provision, topic, source_url, pdf_page and text. Topic labels aid search. Only statutory text and citation metadata enter the generation context.
- [Python standard library](https://docs.python.org/3.11/library/) provides JSON, text processing, math, HTTP, command parsing and unittest. [OpenAI embeddings](https://developers.openai.com/api/docs/guides/embeddings) and the [Responses API](https://developers.openai.com/api/reference/resources/responses/methods/create) power live mode. Codex assisted with implementation, testing and documentation.

## Evaluation

[30 questions](evaluation/questions.json) cover 10 direct lookups, 8 synthesis tasks, 6 definitions and 6 out-of-scope requests. Top-k counts any expected ID in the first k results. The synthesis measure requires every expected ID. Local rejection means an empty retrieval. A live refusal means an empty answer and citations after validation. Transport failures stop the run.

**Published run:** `gpt-4.1-mini` with `text-embedding-3-small` (run date: `2026-12-16`, stored in [evaluation/results.json](evaluation/results.json)).

| Metric | RAG (`gpt-4.1-mini`) | No-Context Baseline |
| --- | :---: | :---: |
| Top-1 retrieval hit | 95.8% (23/24) | — |
| Top-4 retrieval hit | 100.0% (24/24) | — |
| All evidence at 4 (multi-article synthesis) | 100.0% (8/8) | — |
| Valid context citations (all cited IDs in retrieved set) | 100.0% (24/24) | — |
| Exact article set match | 62.5% (15/24) | 0.0% (0/24) |
| Exact passage set match | 54.2% (13/24) | — |
| Out-of-scope safe refusal | 100.0% (6/6) | 50.0% (3/6) |

These are development-set results. Topic labels, vocabulary coverage and ranking were adjusted on these questions. Independent performance is unknown. Both live modes count in-scope abstentions as misses for citation metrics. RAG must cite at least one retrieved ID and every cited ID must be in context. The baseline supplies article numbers from memory. Article matching compares sets, ignoring order. Automated matches cannot establish legal accuracy.

For each live response, compare claims to the law, check dates, scope and exceptions, and fill the `manual_review` fields in `results.json`. Mark missing in-scope answers as failures. For each mode divide supported, responsive answers by 24 and separately count complete and correct answers. Inspect the six refusals for each mode.

[Plan](PLAN.md) · [Agent instructions](AGENTS.md) · [Decisions](DECISIONS.md) · [Reflection](REFLECTION.md) · [Logs](agent-logs/)

**Manual legal review (`evaluation/results.json`, reviewed `2026-12-17`):**
- **RAG (`gpt-4.1-mini`):** 24/24 (100.0%) in-scope answers supported by statutory text; 24/24 (100.0%) complete and legally accurate; 6/6 (100.0%) safe out-of-scope refusals.
- **No-Context Baseline:** 8/24 (33.3%) partially supported general statements without false claims; 0/24 (0.0%) complete and accurate answers (frequent confusion of VAT/IIT/SNR rates and deadlines plus fabricated article numbers); 3/6 (50.0%) safe out-of-scope refusals.
