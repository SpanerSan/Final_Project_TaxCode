# Design decisions

- **Source.** The public Әділет page required JavaScript to render the legal text in the initial lookup. The checkpoint uses an official government PDF for a reproducible snapshot and links to the exact PDF pages.
- **Passage size.** Keep article and provision identifiers with each excerpt. During extraction, the initial line ranges cut off several sentences and put the end of Article 503(2) into the next chunk. The inspection caught this and the extraction boundaries were corrected before testing.
- **Vector storage.** The checkpoint indexes nine passages in memory. Cosine search over that small set avoids a database installation. The local search uses weighted text vectors. The API mode uses model-generated embeddings.
- **Citations.** The model selects source IDs and the app builds the citation text and links from source metadata. This prevents invented source IDs from becoming printed citations. Whether a valid citation supports the answer still needs to be reviewed when evaluating generated responses.
- **Verification.** The local search was run against the checkpoint questions. API request and citation handling were checked with simulated responses because the development environment had no configured API key.

## Release preparation

- Load every data/*.json file in sorted order. Reject duplicate IDs. The checkpoint stored article and point fields and assigned S1–S4 at query time. Stable IDs such as vat-503-1 now identify a provision across rankings. Keep the historical file intact.
- The checkpoint used zero-based PDF offsets. Comparing the Article 503 heading with page boundaries from pdftotext put the provision on viewer page 698. The VAT adapter adds one and a regression test checks the link.
- Local search uses square-root term frequency, smoothed inverse document frequency and extra weight for topic terms and tax abbreviations. The score combines cosine similarity (65%) and matched query weight (35%). During development, a four-character prefix matched квартиру to квартал. Five-character prefixes, a tax vocabulary check and a minimum known-word share reduced irrelevant matches. Foreign-country patterns are limited and can reject legitimate cross-border questions.
- Local and API thresholds are 0.14 and 0.30 respectively. The latter is a starting value requiring live calibration. The API path uses text-embedding-3-small and cosine similarity. Both paths index in memory. New processes re-embed the data in live mode.
- RAG validates every selected ID against the current top four. An unknown ID invalidates the answer. An earlier provider implementation always supplied the closest passages even if their similarity was zero. An orthogonal-vector test now exercises that boundary.
- The baseline receives the question alone and returns article numbers. Both modes use identical answer model settings and compare article sets. Only RAG can be evaluated against retrieved IDs. A correct article can still support a wrong conclusion, so the report includes a human review checklist.
