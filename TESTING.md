# Testing Guide

## Overview

This repository provides a multi-provider test runner for executing the Jakarta Data 1.1 TCK against Jakarta EE application servers (Open Liberty, GlassFish, and WildFly).

The project is structured as a multi-module Maven reactor:
* `runners/runner-liberty`: Open Liberty managed runner module
* `runners/runner-glassfish`: GlassFish managed runner module (Phase 2)
* `runners/runner-wildfly`: WildFly managed runner module (Phase 3)

---

## Prerequisites

Before running the tests, verify your environment:

* **JDK 17 or 21** (building `jakartaee/data` `1.1.0-SNAPSHOT` locally requires **JDK 21+**)
* **Maven 3.9+**
* **Git**
* **Jakarta Data 1.1 TCK in local Maven repository (`~/.m2`)**:
  ```bash
  git clone https://github.com/jakartaee/data.git
  cd data
  mvn clean install -DskipTests
  ```
* Pre-built target runtime:
  * Open Liberty development build image (e.g. `/d/opensource/open-liberty/dev/build.image/wlp`, or auto-created by `liberty-maven-plugin`)
  * GlassFish 8 distribution (e.g. `/d/opensource/glassfish/glassfish8`, or auto-provisioned via `-Pglassfish-auto-provision`)
  * WildFly distribution (e.g. `/d/opensource/wildfly/dist/target/wildfly`)

Verify Java and Maven:
```bash
java -version
mvn -version
```

---

## Running TCK Tests

Use Maven's `-pl` (project list) flag to select the target runner module.

### Optional container credentials

The runner does not define default management credentials. If your target container
requires TCK credentials, pass them as Maven user properties for that run:

```bash
mvn test -pl runners/runner-liberty \
  -Dtck_username="$TCK_USERNAME" \
  -Dtck_password="$TCK_PASSWORD" \
  "-Dtest=AsyncTests"
```

Set `TCK_USERNAME` and `TCK_PASSWORD` in your shell or secret manager first;
do not put real credentials in a POM, command saved in shell history, or shared logs.
Only supply credentials to the runner that needs them.


### 1. Open Liberty Runner (`runners/runner-liberty`)

#### Run an entire TCK test class:
```bash
mvn test -pl runners/runner-liberty \
  "-Dliberty.installDirectory=/d/opensource/open-liberty/dev/build.image/wlp" \
  "-Dtest=AsyncTests"
```

#### Run a specific test method:
```bash
mvn test -pl runners/runner-liberty \
  "-Dliberty.installDirectory=/d/opensource/open-liberty/dev/build.image/wlp" \
  "-Dtest=AsyncTests#testAsynchronousInsertExceptionalCompletion"
```

#### Run persistence unit / stateful tests:
```bash
mvn test -pl runners/runner-liberty \
  "-Dliberty.installDirectory=/d/opensource/open-liberty/dev/build.image/wlp" \
  "-Dtest=StatefulPersistenceEntityTests#testModifyPersistedEntity"
```

### 2. GlassFish Runner (`runners/runner-glassfish` - Phase 2)

#### Option A: Auto-provision GlassFish 8 (no manual download required)

The `glassfish-auto-provision` Maven profile downloads and unpacks the GlassFish 8 distribution from Maven Central (HTTPS, checksum-verified) into `target/glassfish8` before tests run:

```bash
mvn test -pl runners/runner-glassfish \
  -Pglassfish-auto-provision \
  "-Dtest=CDITests"
```

#### Option B: Use a pre-installed GlassFish 8 distribution
```bash
mvn test -pl runners/runner-glassfish \
  "-Dglassfish.home=/d/opensource/glassfish/glassfish8" \
  "-Dtest=CDITests"
```

#### Verify async and persistence TCK tests:

```bash
mvn test -pl runners/runner-glassfish \
  -Pglassfish-auto-provision \
  "-Dtest=AsyncTests"

mvn test -pl runners/runner-glassfish \
  -Pglassfish-auto-provision \
  "-Dtest=StatefulPersistenceEntityTests"
```

### 3. WildFly Runner (`runners/runner-wildfly` - Phase 3)

#### Run against WildFly:
```bash
mvn test -pl runners/runner-wildfly \
  "-Dwildfly.home=/path/to/wildfly" \
  "-Dtest=AsyncTests"
```

### 4. Cross-Provider Execution

Run the same test across all configured runner modules sequentially:
```bash
mvn test \
  "-Dliberty.installDirectory=/d/opensource/open-liberty/dev/build.image/wlp" \
  "-Dglassfish.home=/d/opensource/glassfish/glassfish8" \
  "-Dwildfly.home=/path/to/wildfly" \
  "-Dtest=AsyncTests"
```

---

## Resuming Interrupted Runs (PowerShell Helper)

`scripts/continue-run.ps1` inspects Surefire `TEST-*.xml` reports and re-runs only test suites that have not previously passed, with validation in `scripts/validate-continue-run.ps1`:

```powershell
./scripts/continue-run.ps1 -Test "ee.jakarta.tck.data.web.async.AsyncTests,ee.jakarta.tck.data.core.cdi.CDITests" -DryRun
```

> **Note:** Updating `scripts/continue-run.ps1` for per-runner report directories (`runners/runner-*/target/surefire-reports`) and `-Runner` selection is tracked in [Issue #8](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/8).

---

## Runtime Verification

### Provider Verification Matrix
| Runner Module | Verified Passing | Current Gaps / Open Issues |
| :--- | :--- | :--- |
| `runner-liberty` | `AsyncTests`, `StatefulPersistenceEntityTests` | Persistence 4.0 query annotations (Liberty runtime limitation) |
| `runner-glassfish` | `CDITests` (`2/2`) | `AsyncTests` & persistence verification pending ([#9](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/9), [#19](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/19)); auto-provisioning via `-Pglassfish-auto-provision` |
| `runner-wildfly` | Reactor compilation | EE 11 protocol, `DefaultDataSource` & verification ([#10](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/10)) |

### Verifying Open Liberty Feature Installation
When validating tests against Open Liberty, confirm from server console output that `data-1.1` is installed:
```text
CWWKF0012I: The server installed the following features: [..., data-1.1, ...]
```
The server must not fall back to `data-1.0`.

### Database Configuration

#### Open Liberty
`runner-liberty` automatically packages Apache Derby jars (`derby`, `derbytools`, `derbyshared`) into `${wlp}/usr/shared/resources/derby` and initializes `DefaultDataSource` in `server.xml`, eliminating the need for an external database daemon.

#### GlassFish
* **Derby database path**: The `DerbyPool` connection pool is created via `postBootCommands` with `databaseName=${glassfish.home}/domains/domain1/config/derbyDB`, scoping Derby database files to the GlassFish domain config directory.
* **Derby network**: GlassFish starts an embedded Derby network server on `localhost:1527` (`enableDerby=true` in `arquillian.xml`), so Derby is not exposed to external network interfaces.
* **JUnit 5 autodetection**: If GlassFish-managed container test discovery requires it, add `junit.jupiter.extensions.autodetection.enabled=true` as a Surefire system property variable (tracked per [CONTRIBUTING.md](CONTRIBUTING.md) runtime-verification notes).

---

## Diagnosing & Reporting Failures

When a TCK test fails, determine whether the failure belongs to the runner harness or the underlying runtime implementation:

### Harness / Configuration Issue (Fix in this repo)
* Port or JNDI binding conflicts
* Arquillian adapter classpath collision or protocol mismatch
* Embedded Derby / datasource driver missing from server shared resources
* Arquillian container lifecycle timeout

### Runtime Implementation Defect (Report to server vendor)
* Internal NPE or ClassCastException during persistence-unit bootstrap (e.g. Open Liberty #35697)
* Missing implementation for Jakarta Persistence 4.0 query annotations
* Unsupported repository return types or async stage lifecycle violations

Surefire XML reports can contain system properties, including `tck_password` when supplied and host `env.*` values. Do not upload or paste raw `TEST-*.xml` files publicly. Redact the entire XML `<properties>` section (including credential and environment entries) before sharing; inspect ordinary Maven logs too. Keep raw reports local unless they have been reviewed and sanitized.

When filing an issue, provide:
1. Target runner module (`runner-liberty`, `runner-glassfish`, or `runner-wildfly`)
2. Exact Maven command line
3. Full stack trace and server log excerpt
4. Java, Maven, `jakarta.data-tck` version, and target server version/commit

---

## Compare Surefire reports

The report reads local `TEST-*.xml` files under the runner modules'
`target/surefire-reports` directories. It does not start a runtime or run tests.
Python 3 is sufficient; no extra Python packages are required.

```bash
python3 scripts/tck_report.py > tck-comparison.md
python3 scripts/tck_report.py --format csv > tck-comparison.csv
python3 -m unittest discover -s scripts -p 'test_tck_report.py'
```

Pass `--root /path/to/checkout` to read reports from a different checkout.
The comparison summarizes pass, fail, error, and skip counts by test class.
Missing data is not treated as zero, and different observed counts are
highlighted. Remove stale reports before running the TCK for a new comparison.
