# Issues & Contributor Roadmap

This guide helps contributors navigate the open backlog for **Jakarta Data TCK Multi-Provider Runner**, choose an issue that fits their environment and skills, and understand how tasks relate across modules.

> **Live Issue Tracker:** Issue status changes as PRs merge. Always check the live [Open Issues](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues) page before starting work:
> * All Open Issues: <https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues>
> * Starter Issues (`good first issue`): <https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/labels/good%20first%20issue>
> * Security & Hardening (`security`): <https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/labels/security>

---

## Quick Start: Issues Requiring No Local Application Server

You **do not** need Open Liberty, GlassFish, or WildFly installed to make meaningful contributions. These issues can be completed and verified locally using only Git, Maven (`mvn -B validate`), Python 3, or PowerShell:

| Issue | Focus Area | Tools Needed | Track |
| :--- | :--- | :--- | :--- |
| [#25](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/25) | Harden `scripts/tck_report.py` against CSV formula injection & malicious/oversized XML | Python 3 (`unittest`) | `security`, `good first issue` |
| [#28](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/28) | Link GitHub Private Vulnerability Reporting in `SECURITY.md` & expand `.gitignore` | Markdown / Git | `security`, `good first issue` |
| [#16](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/16) | Add `.github/ISSUE_TEMPLATE/` and `.github/PULL_REQUEST_TEMPLATE.md` | Markdown / YAML | `documentation`, `good first issue` |
| [#8](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/8) | Update & harden `scripts/continue-run.ps1` and `validate-continue-run.ps1` | PowerShell (`pwsh`) | `bug`, `good first issue` |
| [#27](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/27) | Prevent `tck_password` / `env.*` leakage in Surefire XML reports & `pom.xml` | Maven / Docs | `security`, `good first issue` |
| [#20](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/20) | Deduplicate shared dependencies & Surefire config into root `pom.xml` / `runner-common` | Maven (`mvn validate`) | `enhancement`, `good first issue` |
| [#13](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/13) | Add GitHub Actions CI workflow, Dependabot config, and security scanning | GitHub Actions / YAML | `enhancement`, `help wanted` |

---

## Prioritized Issue Roadmap

### P1 — Core Multi-Provider Verification & High-Priority Security

These issues convert the harness from a single verified runtime (`runner-liberty`) into a reliable, automated multi-provider runner and resolve high-priority security findings:

| Priority | Issue | Summary | Affected Area | Related |
| :---: | :--- | :--- | :--- | :--- |
| 1 | [#19](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/19) | Fix `runner-glassfish` `AsyncTests` injection error, `persistence.xml` packaging, and idempotent `DerbyPool` setup | `runners/runner-glassfish` | Blocks full validation in `#9` |
| 2 | [#9](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/9) | Complete `runner-glassfish`: optional auto-provisioning (HTTPS + SHA-256), domain-scoped Derby path, and verification | `runners/runner-glassfish`, `TESTING.md` | Coordinate with `#19`, `#26` |
| 3 | [#10](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/10) | Complete `runner-wildfly`: EE 11 Servlet protocol, `DefaultDataSource` setup, and TCK verification | `runners/runner-wildfly`, `TESTING.md` | Required before `#22` smoke baseline |
| 4 | [#13](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/13) | Add CI workflow (`mvn test-compile`, `test_tck_report.py`, SHA-pinned actions, OSV/Trivy, Gitleaks, SBOM, `.github/dependabot.yml`) | `.github/workflows/` | Sanitizes artifacts (`#27`) |
| 5 | [#24](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/24) | Isolate `sigtest-maven-plugin` from `compile` scope to eliminate vulnerable `guava` / `plexus-utils` / `commons-lang3` transitives | `pom.xml`, `runners/*` | Coordinate with `#7`, `#20` |
| 6 | [#25](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/25) | Neutralize CSV formulas (`=`, `+`, `-`, `@`, `\t`, `\r`), reject inline `<!DOCTYPE`/`<!ENTITY>`, cap XML size, and skip symlinks | `scripts/tck_report.py`, `scripts/test_tck_report.py` | Standalone PR |

---

### P2 — Security Hardening, Build Alignment & Onboarding

| Priority | Issue | Summary | Affected Area | Related |
| :---: | :--- | :--- | :--- | :--- |
| 7 | [#26](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/26) | Bind Open Liberty `httpEndpoint` to `${tck_hostname}` (`localhost`) instead of `*`, default `allowConnectingToRunningServer=false`, and restrict GlassFish Derby access | `runner-liberty`, `runner-glassfish` | Coordinate with `#9`, `#19` |
| 8 | [#27](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/27) | Remove unnecessary hardcoded `tck_password` defaults in `pom.xml` and document redacting Surefire `<properties>` before sharing `TEST-*.xml` | `pom.xml`, `runners/*`, `TESTING.md` | Coordinate with `#13`, `#16` |
| 9 | [#12](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/12) | Align JDK 21+, `shrinkwrap-bom`, Surefire `3.6.1`, core plugin pinning, `mvnw` checksum, `https://` XSDs, and snapshot repository profile | `pom.xml`, `README.md`, `TESTING.md` | Upstream `jakartaee/data` alignment |
| 10 | [#28](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/28) | Add live GitHub advisory URL and triage SLA to `SECURITY.md`; ignore `*.env`, `*.pem`, `*.key`, `*.jks`, `*.p12` in `.gitignore` | `SECURITY.md`, `.gitignore` | Private Vulnerability Reporting enabled |
| 11 | [#16](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/16) | Add `.github/ISSUE_TEMPLATE/` (bug, new server, runtime triage) and `.github/PULL_REQUEST_TEMPLATE.md` with security checklist | `.github/` | References `#27` |

---

### P3 — Execution Flexibility, TCK Coverage & Developer Experience

| Priority | Issue | Summary | Affected Area | Related |
| :---: | :--- | :--- | :--- | :--- |
| 12 | [#11](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/11) | Add Maven profiles for TCK test groups (`web`, `persistence`, `signature`), EE profiles, and managed vs. remote container modes | `pom.xml`, `runners/*`, `TESTING.md` | Enables repeatable group runs |
| 13 | [#18](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/18) | Add Jakarta Data `1.0` (`1.0.2`) vs. `1.1` (`1.1.0-SNAPSHOT`) profiles and verify Arquillian/Jakarta BOM compatibility | `pom.xml`, `TESTING.md` | Pairs with `#12` |
| 14 | [#7](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/7) | Automate JDK `jimage extract` and complete `-Dgroups=signature` support across all three runners | `pom.xml`, `runners/*` | Pairs with `#24` |
| 15 | [#8](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/8) | Update `scripts/continue-run.ps1` for `-Runner` / per-module Surefire paths, drop `clean`, add `mvn.cmd` input validation, prohibit DTDs, and isolate validation in `$env:TEMP` | `scripts/continue-run.ps1`, `scripts/validate-continue-run.ps1` | Standalone PR |
| 16 | [#6](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/6) | Provide missing `logging.properties` and standardize JUL logging configuration across Liberty, GlassFish, and WildFly | `runners/*` | Standalone PR |
| 17 | [#21](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/21) | Resolve Windows cross-drive Surefire Boot Manifest-JAR `.dumpstream` warning (`'other' has different root`) | `pom.xml` / `runners/*` | Windows DX |
| 18 | [#20](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/20) | Refactor duplicated dependencies and Surefire configuration into root `pom.xml` or a `runner-common` POM | `pom.xml`, `runners/*` | Pairs cleanly with `#24` |

---

### P4 — Ecosystem Expansion (After Core 3 Providers Are Verified)

| Priority | Issue | Summary | Affected Area | Prerequisite |
| :---: | :--- | :--- | :--- | :--- |
| 19 | [#22](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/22) | Define the shared multi-provider smoke suite and Provider Capability Matrix first; then onboard `runner-payara` and/or `runner-tomee` | `TESTING.md`, `runners/*` | Sequence Payara/TomEE after `#9`, `#10`, `#19` pass the smoke suite |

---

## How to Pick Up & Ship an Issue

1. **Comment on the issue first** so other contributors know it is claimed and you can clarify scope with the maintainer.
2. **Create a focused branch from `main`** (e.g., `fix/25-harden-tck-report` or `feat/10-wildfly-ee11`):
   ```bash
   git checkout main
   git pull --ff-only
   git checkout -b <type>/<issue-number>-<short-description>
   ```
3. **Keep PRs focused to one issue** (or closely coupled pairs when explicitly noted). Do not mix unrelated refactorings into bug-fix PRs.
4. **Run the relevant local checks before opening a PR:**
   * Maven reactor validation (all PRs):
     ```bash
     mvn -B validate
     ```
   * Python report unit tests (for `scripts/tck_report.py` changes):
     ```bash
     python -m unittest discover -s scripts -p "test_tck_report.py" -v
     ```
   * PowerShell helper validation (for `scripts/continue-run.ps1` changes):
     ```powershell
     pwsh -NoProfile -File ./scripts/validate-continue-run.ps1
     ```
   * Working-tree hygiene:
     ```bash
     git diff --check
     ```
5. **Observe security hygiene:**
   * Never commit tokens, passwords, private keys, or internal URLs.
   * Never attach raw `TEST-*.xml` Surefire files publicly without stripping `<properties>` (`tck_password` and `env.*`).
   * Keep runtime implementation bugs separate from harness fixes per [CONTRIBUTING.md](CONTRIBUTING.md#runtime-specific-defects-vs-runner-issues).

For detailed contribution workflows, architecture rules, and module creation steps, see [CONTRIBUTING.md](CONTRIBUTING.md) and [TESTING.md](TESTING.md).
