# Speko turn evidence receipt

A standalone portfolio prototype inspired by the voice-agent evaluation workflow described on [Speko's YC page](https://www.ycombinator.com/companies/speko). Independent, not affiliated or integrated, and not a claim of an existing bug or missing feature.

A voice agent's call can sound complete while its final claim disagrees with the evidence used to verify the task. This hypothetical library-hours call check compares the expected answer, a pre-extracted final spoken answer, and final verification evidence from the expected source revision. All three must match. A missing verification is not evidence of success.

## Run

Python 3.10+ (standard library only).

```sh
python main.py demo.json
python -m unittest -v
```

The demo is entirely invented: a library open Saturday 10:00–16:00. Four scripted trials yield one PASS and three HOLD cases: a spoken promise of 18:00 contradicts the correct verification, a correct spoken answer has no verification, and a verification has an old schedule revision even though the hours match. The batch is HOLD (exit 1).

Exit 0 = PASS (all calls have matching evidence); 1 = HOLD (one or more held calls or empty batch); 2 = INVALID fixture, with JSON error on stdout for malformed data/file errors. A pass concerns only this evidence check; it is not an overall call quality or release rating.

## Input

One object with calls array. Each row has exactly:
- id, expected_revision: nonempty trimmed strings, unique id per batch.
- expected: object with day (English weekday), opens and closes (local 24-hour HH:MM; same-day opening interval).
- spoken: same structured answer or null when the final spoken claim is missing.
- verified: null if final verification absent; otherwise object with revision (string) and answer (same hours object).

Unknown/missing fields, duplicate call IDs and JSON keys, invalid times, and incorrect field types are rejected. Reports sort by ID. Empty arrays are valid but HOLD. A given call can hold for multiple reasons.

## Boundaries

No real calls, audio, speech recognition, synthesis, language-model inference, external tools, or live services. Fictional public library opening hours only. Inputs must be extracted and authenticated by the caller; a claimed revision does not prove source authenticity. The example is not a natural-language extractor or scheme for evaluating people. Closed days, overnight hours, timezones, holidays or multiple opening intervals are out of scope.
