# Release session, part 3 of 3 – checks and documentation

Selected request and output from the same session as parts 1 and 2.

> User – After making all edits, run `python3 evaluate.py` and `python3 -m unittest discover -s tests -v`, fix any errors until everything passes cleanly, and summarize all changes made.

The agent created a fresh virtual environment and installed requirements with --no-index. Local evaluation output follows.

    Metric                                   LOCAL
    Top-1 hit                               100.0%
    Top-4 hit                               100.0%
    All evidence at 4 (synthesis)           100.0%
    Out-of-scope rejection                  100.0%

Selected unittest output

    test_both_modes_and_report (test_rag.ProviderTests.test_both_modes_and_report) ... ok
    test_unsupported_or_invented_source (test_rag.ProviderTests.test_unsupported_or_invented_source) ... ok
    Ran 9 tests in 0.037s

    OK

README distinguishes the development set from independent validation. REFLECTION is an agent draft for team review.
