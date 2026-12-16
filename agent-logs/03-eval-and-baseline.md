# Release session, part 2 of 3 – evaluation

Selected request and command output from the same session as part 1.

> User – Runs a `--baseline` pass (calling the same chat model WITHOUT any retrieved Tax Code passages) on the same 30 questions.

The initial local search returned tax passages for q26 and q30. The agent adjusted prefix matching and vocabulary checks, then reran `python3 evaluate.py`.

    q26 (no match)
    q30 (no match)

The evaluation records any hit and complete synthesis coverage separately. API requests were simulated in tests. No live comparison scores were produced. The team needs to run the live comparison and review the responses.
