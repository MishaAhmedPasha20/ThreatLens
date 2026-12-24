# Source distribution inventory

This candidate ships source, dependency manifests and reviewed synthetic examples. Install dependencies locally. Exclude virtual environments, node_modules, built bundles, scanner images, OSV archives and model weights from the source ZIP.

## Local metadata review

All 28 Windows requirement pins matched installed versions. Metadata includes MIT, BSD, Apache-2.0, MPL-2.0, PSF-2.0 and dual-license choices. Colorama's installed license file contains the three BSD conditions. The npm lock lists MIT, ISC, Apache-2.0, MPL-2.0, BSD, BlueOak and combined terms. The unlabeled root is the private frontend package. Platform-specific optional packages in the lock may be absent on Windows.

For any future bundled build, inventory the actual files, preserve applicable copyright, license and notice texts and review source availability obligations for MPL-covered files. Review scanner, rule, advisory and model terms independently before any redistribution. This inventory covers local metadata, not a legal clearance or an online vulnerability audit.

Ollama is a separate MIT-licensed runtime. The [Qwen 2.5 3B research license](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct/blob/main/LICENSE) limits the selected model to noncommercial research or evaluation under that grant. Never include the model with ThreatLens.

## Notices and scope

[Original ThreatLens code](../LICENSE) is MIT, copyright (c) 2026 Misha Ahmed Pasha. That grant does not relicense third-party software or data. The [version and license inventory](dependency-licenses.json) lists both Python manifests and the 279 npm dependency entries, including optional targets. The two manifests contain the same 28 pins. Metadata was checked against the Windows environment, including 209 installed npm entries. Other targets use lockfile metadata only.

Keep package license files intact at installation. In particular, retain es-toolkit/NOTICE (including Lodash attribution), playwright-core/NOTICE (including Puppeteer attribution) and prettier/THIRD-PARTY-NOTICES.md from the installed npm packages. Keep the certifi and lightningcss MPL notices. No dependency source, executable, generated frontend bundle or modified covered file is part of this source candidate. The inventory does not substitute for license texts if the distribution changes.

## Scanner and data review

| Separate component | Upstream terms and distribution decision |
| --- | --- |
| Semgrep CE 1.189.0 | [LGPL 2.1 engine and distinct rule terms](https://docs.semgrep.dev/licensing). The launcher runs a separate pinned image with the local synthetic-marker rule. No registry or Pro rule pack ships. |
| OSV-Scanner 2.8.1 | [Apache-2.0](https://github.com/google/osv-scanner). Keep the independent image outside the ZIP. Review any image redistribution including base layers and applicable notices separately. |
| BusyBox 1.37.0 | [GPLv2](https://busybox.net/license.html). Used by the separate isolation probe. No binary redistribution or source offer is part of this candidate. |
| OSV PyPI archive | External advisory data has source-specific terms. For example, [GitHub Advisory Database](https://github.com/github/advisory-database) uses CC BY 4.0. Do not infer a single license from the scanner. The ZIP excludes the archive and advisory text. |
| Docker Desktop | User-provisioned prerequisite under its [own terms](https://docs.docker.com/subscription/desktop-license/). Check eligibility before use. No Docker installer or subscription is supplied. |
| Ollama and Qwen | Separate [MIT runtime](https://github.com/ollama/ollama/blob/main/LICENSE) and research-only model as described above. Neither ships in the archive. |

Scope is the source ZIP only. No conclusion is made about redistributing whole images, advisory databases, model weights, prebuilt bundles or vendor services.
