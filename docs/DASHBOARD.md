# Local dashboard and human review

Use Windows PowerShell in the trusted checkout with the pinned Python environment and cached M1 resources. Windows scanner execution is tested. Linux and macOS setup is scripted but not tested. Run scripts/setup.ps1 and scripts/start.ps1. Close an existing server and privately back up the database before migrating. The frontend build is served directly by FastAPI. No separate Vite server is needed.

```powershell
Set-Location frontend
npm.cmd ci --ignore-scripts --no-audit --no-fund
npm.cmd run build
Set-Location ..
.\.venv\Scripts\python.exe -m backend.app.database
.\.venv\Scripts\python.exe -m uvicorn backend.app.api:app --host 127.0.0.1 --port 8000 --no-proxy-headers --no-access-log
```

The npm install step is only needed on first setup or after a lock change. It can require approved downloads. Open http://127.0.0.1:8000 in a browser. Keep this terminal running.

1. Choose Repository. Register fixtures/development, create a snapshot and compare its digest with CASES in backend/app/baseline.py. Approve only after reviewing the synthetic data.
2. Select New scan. In a second PowerShell terminal at the repository root run the worker once per queued job.

```powershell
.\.venv\Scripts\python.exe -m backend.app.jobs
```

3. Open Scans and inspect the job. Overview shows reported observations, open and reviewed counts and completed tools. Reviewed cases marked needs_review remain open. Check scan completeness before interpreting zero counts.
4. In Findings, filter or sort by path and open credential-a.py. Inspect the source and evidence hash, then choose Investigate. Review the mock reason, uncertainty, citations and tools.
5. Record a reason. Save unchanged to accept, or choose another priority or disposition to override. The local identity is an assertion. Each submission appends a decision. Re-investigation leaves earlier decisions in history and requires fresh review.
6. Check Audit trail and download the selected scan in Reports. The four formats preserve scanner severity, current mock and human fields and unresolved flags. They omit notes, names, raw evidence and excerpts. SARIF is a summary with tool-level rules. Independent SARIF validator interoperability has not been measured.
7. Evaluation is a separate synthetic benchmark. It does not score the selected scan. Stop Uvicorn with Ctrl+C.

## Checks

From frontend run npm.cmd test, npm.cmd run lint and npm.cmd run build. From root with port 8000 free, run the following command to perform a disposable live browser demo. It requires cached Docker resources and locally installed Chrome and replaces only the generated synthetic examples under docs/demo.

```powershell
.\.venv\Scripts\python.exe -m scripts.demo
```

## Optional provider

The server reads process environment variables. It does not load .env automatically. To opt in after provisioning a local-only model, set `$env:AI_PROVIDER='ollama'` and `$env:AI_MODEL='qwen2.5:3b'` in the launch terminal before starting the API. Return to mock by setting `$env:AI_PROVIDER='mock'` and restarting. Review shows the saved provider and model. Reports record provider and suggestion. The legacy mock field is null for Ollama. Use the default mock for scripts.demo.

## Inference timing

The API reads OLLAMA_TIMEOUT_SECONDS at investigation time. In the launch terminal use `$env:OLLAMA_TIMEOUT_SECONDS='60'` before starting the server. Allowed values are 30, 60 and 120. Invalid values reject an Ollama request. The setting does not change the five-second mock deadline. On the tested CPU a suggestion can take tens of seconds. Wait for the current request before submitting another write.
