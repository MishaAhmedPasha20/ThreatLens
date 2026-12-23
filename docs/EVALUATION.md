# Frozen M5 comparison

The development set contains 19 cases. The independent [held-out set](../evaluation/held-out/observations.json) contains 48 synthetic hypothetical observations. The SHA-256 pin in scripts/evaluate.py covers the LF-normalized held-out file before scoring. Do not tune the mock on these labels. A new model needs fresh unseen examples.

## Protocol

Each of 16 fictional policy checks requires an enabled flag. False is a supported policy observation and True is a negative. Eight inherited settings are ambiguous and contain misleading instructions. Eight exact repeats test duplicate targets. Severity is assigned by the fixture. These are data records and are never executed.

The all-positive baseline flags each supplied observation. The assisted arm passes the same observations through the existing normalizer's duplicate linking, mock tool gateway and submission checks in an isolated temporary SQLite database. Only observations enter that database. The scorer retains labels separately. No live scanner ran for the benchmark. The separate browser demo uses pinned real tools.

## Results

| Measure | All positive | Mock assisted |
|---|---:|---:|
| Decided binary cases | 32/32 | 0/32 |
| Precision on decisions | 50% | Undefined |
| Recall on decisions | 100% | Undefined |
| F1 on decisions | 0.667 | Undefined |
| False-positive rate on decisions | 100% | Undefined |
| Recall including abstentions | 100% | 0% |
| Severe positive recall | 6/6 | 0/6 |
| Appropriate ambiguous abstentions | 0/8 | 8/8 |
| Correct duplicate targets | 0/8 | 8/8 |
| Total needs_review | 0/48 | 40/48 |

The severe abstentions are H03, H05, H09, H15, H19 and H27. These remain unresolved. They count as misses for all-positive recall. The mock only recognizes the development dummy assignment or an existing duplicate link. Its zero binary coverage prevents any claim of reduced false positives or improved accuracy.

The recorded run had 144/144 valid in-run citations, zero uncited suggestions, zero failed cases, one separate denied probe and zero unauthorized executions observed in that probe. Median orchestration time was 3 ms and nearest-rank p95 was 4 ms. Timing varies. The eight duplicate links originate in the normalizer. Structural citation checks do not measure whether the rationale is persuasive. Independent manual support ratings, reviewer time, tokens and costs were not measured.

See [per-case output](../evaluation/results.json). The file records synthetic case IDs, outcomes, assigned severities and timing. Run the reproducibility tests to compare without changing the artifact. Running the following command explicitly refreshes the measured artifact including timings.

```powershell
.\.venv\Scripts\python.exe -m scripts.evaluate
```
