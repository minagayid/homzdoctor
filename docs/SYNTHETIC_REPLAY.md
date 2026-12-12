# Offline notes-only regression

Run from backend with project dependencies installed and Python 3.12. Use python scripts/synthetic_replay.py --download to retrieve and verify pinned files in a temporary directory. Changed files are rejected before parsing. No records are sent to an inference service or added to the database. Never supply real records.

- [Synthea April 2020 sample](https://synthetichealth.github.io/downloads.html), unrestricted simulated data. Credit Walonoski et al., [Synthea](https://doi.org/10.1093/jamia/ocx079). From 53,346 encounters take only 80 distinct nonempty reason descriptions. These are English labels, not patient narratives.
- [MedSynth](https://github.com/e2llm/medsynth), MIT. Use only the Egyptian Arabic synthetic narrative fields of 20 Delta and 12 Tahrir samples. No dataset files are redistributed.

On 12 Dec 2026, 102 of 112 notes alone defaulted to low-risk information when no escalation matched. After adding abstention, 102 returned insufficient data. The same nine emergency flags and one human review flag remained in aggregate. Whitespace variants produced identical states. None of these records supply reviewed triage labels. Outputs are software behavior only. This does not establish the correctness of any flag or authorize clinical use.

Keep clinical review separate. Have qualified independent reviewers assess the blinded fictional inputs, including omissions and false alerts, before viewing outputs. Record disagreements and adjudication. The public visit-summary demo stays fictional.
