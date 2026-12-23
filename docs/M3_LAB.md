# Milestone 3 mock investigator lab

Run in Windows PowerShell at the project root with the M2 environment. No model download, API key or network provider is needed.

## Disposable checks

```powershell
$python = '.\.venv\Scripts\python.exe'
$work = ".threatlens/test-$([guid]::NewGuid().ToString('N'))"
& $python -m pytest -q -p no:cacheprovider backend/tests/test_investigator.py --basetemp $work
& $python -m scripts.check_backend
```

Use a fresh test path each time. Pytest can clear its base directory. Expect 27 M3 tests. The second command uses cached Docker images and the approved archive. It runs the scanners and verifies that the mock investigation of the marker is stored with scoped citations and mandatory review. Its temporary database is discarded.

## Inspect a report

For an existing persistent M2 database, stop the API and worker and back up private storage locally before upgrading. Follow the [M2 lab](M2_LAB.md) from the migration step, including the scan. Running the database command upgrades to 0002. In terminal two use the M2 variables.

```powershell
$history = "$base/findings/$($findings[0].id)/investigations"
$result = Submit-ThreatLensJson $history @{}
$result | Select-Object id,provider,model,policy,state,review_required
$result.calls | Format-Table
$result.evidence | Format-Table
$result.suggestion | Format-List
Invoke-RestMethod "$history/$($result.id)"
Invoke-RestMethod "$base/audit?limit=5"
```

Expect mock, fixture-v1, local-v1, suggested and True. The dummy assignment produces likely_false_positive. Compare the three citation IDs with the evidence receipts. The finding and source are available through the M2 evidence endpoint. The marker reference is available at /api/v1/guidance?q=marker.

Repeat the POST. Compare suggestion fields and evidence digests. Run IDs, evidence IDs, timestamps and latency can differ. GET on the history URL lists recent investigation IDs. A failed or denied run has no suggestion and still requires review.

## Study questions

- Why must the server validate a tool call even when the provider was instructed to follow a policy?
- Why does a citation from an earlier run fail even for the same observation?
- How does a decision to abstain differ from a provider failure?
- Which evidence supports a claim about the dummy marker? What additional information would be required for real deployment conclusions?

The deterministic provider uses exact fixture rules. Tests of injection handling here demonstrate the mock and gateway behavior only. Human decisions and the review UI belong to M4.
