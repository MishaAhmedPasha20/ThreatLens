# ThreatLens v0.1.0-rc.2

Private source candidate for manual GitHub Releases distribution. No tag or hosted service.

## What reviewers can try

Approve the synthetic fixture snapshot, run the offline worker, inspect evidence and compare a suggestion with an append-only human decision. Export JSON, Markdown, HTML or SARIF. See the [five-minute demonstration](docs/PORTFOLIO.md) and [Windows instructions](docs/WINDOWS_SETUP.md).

## Upgrade

Stop the API and worker. Make a verified private backup of SQLite with its associated files before starting. The launcher upgrades through 0004. On failure preserve the original and diagnostic files, stop and investigate. There is no destructive downgrade. Restore a verified backup to a separate location for recovery.

## Limits and release gates

- Windows with Python 3.14 and Node 24 were used for local checks. Linux and macOS remain experimental. The worker requires the desktop-linux context.
- The source archive excludes dependencies, images, OSV data, model weights, local databases and private runs. Provision exact approved scanner inputs before setup. An updated upstream archive can fail the digest check.
- The mock is the default. The RC2 CPU run completed all 48 local Qwen 3B investigations with zero timeouts. All deferred to a reviewer. No binary accuracy estimate is available. Six severe positives remained unidentified. The [evaluation protocol](docs/EVALUATION.md) describes the limits of the policy and local model. Mandatory review applies to every suggestion.
- Before distribution, retain the [MIT notice](LICENSE) and [third-party inventory](docs/DEPENDENCIES.md), preserve approved resource pins and inspect hosted Windows CI on the exact release revision. No hosted run has been verified.

## Verification record

Four focused database tests, 123 backend tests and three frontend tests passed. Local checks included Docker isolation and timeout cleanup, a disposable offline scan, desktop and mobile review, four report formats, an extracted source test and PowerShell startup with cleanly installed dependencies. The new source archive includes the MIT license and separate third-party inventory. The [demo](docs/PORTFOLIO.md) uses the deterministic mock.

A separate clean-install scan with local Qwen produced a suggestion in 47.253 seconds. No review was added, the case remained unresolved and all four exports identified Ollama without the synthetic source marker.
