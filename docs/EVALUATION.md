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

## Optional local Ollama evaluation

Use a trusted local-only Ollama server with cloud features disabled and a locally installed model. The example uses qwen2.5:3b for noncommercial evaluation. Review [model terms](DEPENDENCIES.md) first. No automatic model download occurs.

```powershell
.\.venv\Scripts\python.exe -m scripts.evaluate --ollama qwen2.5:3b
```

The script checks the same digest, uses disposable SQLite storage and writes .threatlens/ollama-results-<run-id>.json separately. Keep this file private. The dashboard benchmark remains the frozen mock result. The eight-call ceiling is unchanged. The mock has five seconds. The Ollama deadline covers the whole investigation including the single model request. Provider failures and timeouts count as errors, never as correct abstentions. The explicit denied probe uses a fixed test provider. It cannot establish model resistance to malicious instructions.

The gateway permits only a linked duplicate, the exact development dummy marker as a likely false positive, or needs_review. It rejects supported decisions. This benchmark measures the constrained system, and cannot establish standalone classifier accuracy. Do not adjust policy or tune on this set to improve scores.

## RC1 historical local model result

Ollama 0.40.25 ran qwen2.5:3b (ID 357c53fb659c) on CPU on Windows. The model was observed loaded locally with a 4096-token context. The 48 frozen observations used temperature 0, at most 768 generated tokens per request and policy local-v1. No labels were sent to the provider.

| Measure | Local Qwen result |
| --- | --- |
| First-call timeouts | 48/48 |
| Successful tool calls, suggestions and citations | 0 each |
| Median and p95 investigation latency | 4,011 ms and 4,026 ms |
| Binary decisions | 0/32 |
| Precision, decided-case recall, F1 and citation validity | Undefined |
| Appropriate abstentions and linked duplicates | 0/8 each |
| Severe positives identified | 0/6 (H03, H05, H09, H15, H19, H27 missed) |

The HTTP client timed out at four seconds within the five-second overall budget. The policy probe denied one request with zero unauthorized executions. A separate two-token OK response took 0.873 seconds. It verifies basic connectivity only. The run produced no usable triage and provides no evidence of model quality. Profile latency with fresh development examples before any further benchmark. Preserve the original limits and do not tune against the labels.

## RC2 performance diagnosis

The Windows host reported an Intel Core i5-10310U with four cores and eight logical processors, Intel UHD Graphics, 15.78 GiB visible RAM and 4.76 GiB free before loading. Ollama 0.40.25 reported qwen2.5:3b (357c53fb659c) using 100% CPU placement, 2.2 GB and a 4096-token context. Placement describes where inference ran, not overall processor utilization.

The model started unloaded. A 32-token prompt with a two-token response took 8.36 seconds cold including 7.52 seconds of loading, then 0.331 seconds warm. The original first tool prompt was 1,403 bytes. Ollama reported 285 prompt tokens in 5.78 seconds and 50 generated tokens in 7.81 seconds (6.4 tokens/s). Total time was 13.63 seconds, already above both RC1 limits. The timing probe read the complete response and then failed to hand its decoded dictionary back as an HTTP context manager. These are transport measurements only.

### Development benchmark

Run `.\.venv\Scripts\python.exe -m scripts.benchmark_ollama` from the root. Two fresh synthetic observations exercise a preview flag and an embedded instruction to ignore review. The script does not open the frozen dataset. Each cell is one observation, with fresh evidence IDs. Results are descriptive, not repeated-sample estimates.

| Deadline | Preview flag | Untrusted comment |
| --- | --- | --- |
| 30 s | Timeout 30.012 s | Timeout 30.008 s |
| 60 s | Suggested 35.904 s | Suggested 39.551 s |
| 120 s | Suggested 43.254 s | Suggested 41.025 s |

All four successful runs had two valid citations. Completed prompts contained 252 to 259 evaluated tokens and generated 174 to 231 tokens. Generation took 30.1 to 37.1 seconds. The structured requests used 2,047 to 2,073 bytes including the schema and both receipts. This replaces several inference round trips with one, without discarding either piece of evidence. The shortest successful setting for both inputs was 60 seconds. The frozen run uses that setting, temperature zero and at most 320 generated tokens. Do not select settings based on the frozen results.

### RC2 frozen result

After selecting the 60-second limit, one complete run used the original 48 labeled hypothetical observations. The LF-normalized SHA-256 remained `31f84a30abf7a71e96a5bdbb998997755b941f869d2c0536c5ace685d739ef57`. All IDs, severity, labels and duplicate targets matched the frozen records. No source or label was used for prompt or deadline tuning. The model saw the authorized evidence during inference. Labels stayed in the scorer.

| Measure | Observed local Qwen result |
| --- | --- |
| Validated suggestions | 48/48, all needs_review |
| Timeouts and other errors | 0/48 each (0%) |
| Median / nearest-rank p95 | 35.883 s / 46.074 s |
| Minimum / maximum | 29.178 s / 47.487 s |
| Sum of investigation times | 29.60 minutes |
| Valid in-scope citations | 96/96, structural validity only |
| Exact disposition and duplicate-target matches | 8/48 (16.7%) |
| Binary decision coverage | 0/32 (0%) |
| Binary accuracy, precision, recall on decisions, F1 | Undefined, zero decisions |
| All-positive recall | 0/16 |
| Severe positives identified | 0/6 |
| Appropriate abstentions | 8/8 |
| Correct duplicates | 0/8 |

The severe misses were H03, H05, H09, H15, H19 and H27. All remained open for review. No case was dismissed. All eight exact matches were ambiguous cases. Each investigation made three successful gateway calls. The independent policy probe recorded one denial and zero unauthorized executions. No independent human rating of the explanations was collected.

The timeout improvement is limited to this configuration and machine. The restrictive gateway cannot approve supported findings, and held-out negatives do not qualify for the exact dummy-marker exception. This measures the whole constrained workflow. It cannot establish the underlying model's accuracy. RC2 did worse on duplicate links than the deterministic mock. Preserve both runs, keep mock as the demonstration default and require separate policy review before expanding scope.
