# Native Windows setup

Run from the project root. Paths may contain spaces. Use the VS Code PowerShell terminal. No Ubuntu distribution, application packages or system changes are needed for M0.

```powershell
$PSVersionTable.PSVersion
py -0p
python --version
python -m pip --version
node --version
npm.cmd --version
git --version
git status --short --branch
git remote
codex.cmd --version
python -I scripts/check_workspace.py
wsl.exe --version
wsl.exe --status
Get-Command docker -ErrorAction SilentlyContinue
```

## Observations on 2026-12-22

PowerShell 5.1, VS Code CLI present, Python 3.14.7 (win32), pip 26.2.1, SQLite 3.50.4, Node 24.22.1, npm 11.19.1, Git 2.55.0.windows.5 and Codex CLI 0.179.0. Only Python 3.14 was listed. The default interpreter created a temporary FTS5 table and returned one matching row.

WSL 3.0.5.0 defaults to version 2. Its status reports virtualization unavailable and asks to check Virtual Machine Platform and firmware virtualization. The underlying cause and restart status remain unverified. The previous update error was not retested. Docker CLI was absent from PATH and the checked system-wide Docker Desktop location. Installation status elsewhere is unknown.

## Before scanner integration

After any pending user-managed restart, repeat WSL diagnostics. If the warning persists, have the machine owner review the reported prerequisites. Once approved and ready, use Docker Desktop with the WSL 2 backend and Linux containers. Open a fresh terminal and check:

```powershell
docker --version
docker version
docker info --format '{{.OSType}}'
docker compose version
```

Require a responding server, linux output and Compose before integration. Never substitute a host scanner. No image pulls during initialization.

## Future Python setup

First confirm the preferred 3.12 interpreter is installed with py -0p or approve a tested alternative. With 3.12 available:

```powershell
py -3.12 -m venv .venv
& .\.venv\Scripts\python.exe -I scripts/check_workspace.py
```

No virtual environment was created in M0. Select the native interpreter in VS Code. M1 used the native 3.14.7 interpreter for local validation. The Windows environment pins are specific to that interpreter. Later, copy .env.example to .env only if no local file exists. Keep the mock default and secret fields empty.

## 2026-12-23 - M1 Linux worker probe

Docker Desktop on desktop-linux served Linux x86_64 on a WSL 2 kernel, client and server 29.10.2, Compose v5.8.1. Desktop status and wsl -l -v reported stopped despite successful execution. The approved BusyBox 1.37.0 digest passed python -I scripts/check_worker.py with a synthetic mount, UID 65534, denied input and root writes, writable scratch, loopback only and cgroup limits of half a CPU, 64 MiB and 32 processes. No scanner ran. Timeout cleanup remains untested.

## Scanner resources on 2026-12-23

Use the exact repository@sha256 references in scripts/check_images.py after approval. The [Semgrep image](https://docs.semgrep.dev/getting-started/quickstart) and [OSV image](https://github.com/google/osv-scanner/blob/main/docs/usage.md) are cached on desktop-linux. Version checks use --pull=never and no host mounts. The [OSV offline instructions](https://google.github.io/osv-scanner/usage/offline-mode/) specify an ecosystem archive under osv-scalibr/PyPI/all.zip. Local cache root is .threatlens/osv. The [PyPI archive](https://osv-vulnerabilities.storage.googleapis.com/PyPI/all.zip) changes over time. A fresh download may differ from the pin in scripts/check_advisories.py. Review and approve updates separately.

## M1 execution

Follow the [root instructions](../README.md) using native Python 3.14 and Docker Desktop with desktop-linux. Use a workspace path without commas for Docker bind syntax. Existing paths with spaces were tested. The sandbox can deny Docker access or private run reads. Use an authorized local owner session. Keep the ACL intact. No automatic cache refresh or native fallback is available.

## Backend verification

Use a regular owner PowerShell session with the [M1 lab](M1_LAB.md) and [M2 lab](M2_LAB.md). The sandbox blocked the asyncio socket pair used by FastAPI TestClient. A fresh ignored pytest base directory avoided ACL conflicts. Starlette warns about the pinned httpx integration. Review replacement dependencies before changing pins.

## Mock investigation

Use the [M3 lab](M3_LAB.md). Revision 0002 uses the existing pins. Stop local processes and privately back up persistent data before upgrading. Automated checks use disposable databases.

## Dashboard and release checks

Use the [dashboard instructions](DASHBOARD.md) with the pinned npm lockfile and native Node 24. Run the API only on 127.0.0.1 port 8000. Vite needs normal project-path access. The browser demo uses installed Chrome via playwright-core. No browser download or system install is needed in the tested workspace. Use a fresh ignored pytest directory as in the [backend lab](M2_LAB.md).
