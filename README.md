# Jakarta Data TCK Multi-Provider Runner

A standalone, multi-provider Maven/Arquillian test runner for executing the **Jakarta Data 1.1 TCK** against **Jakarta EE application servers** (including **Open Liberty**, **GlassFish**, and **WildFly**).

This project provides a fast, repeatable, and vendor-neutral environment for validating Jakarta Data 1.1 TCK scenarios, isolating runtime bugs, and conducting cross-server behavior comparisons without invoking slow monolithic server builds.

---

## Purpose & Architecture

In-tree TCK runners within application server repositories are tightly bound to large CI reactors and locked TCK release tags. This runner provides an independent test harness organized as a **multi-module Maven reactor**:

* **Root Aggregator (`pom.xml`)**: Manages the Jakarta Data 1.1 TCK dependency contract, Arquillian BOMs, JUnit 5 platform, and shared test properties.
* **Open Liberty Runner (`runners/runner-liberty`)**: Configures the Open Liberty managed Arquillian container adapter, server features, and embedded Derby data source.
* **GlassFish Runner (`runners/runner-glassfish`)**: Configures the GlassFish managed Arquillian container adapter and JDBC resources.
* **WildFly Runner (`runners/runner-wildfly`)**: Configures the WildFly managed Arquillian container adapter and runtime properties.

```text
jakarta-data-tck-ee-runner/                       <-- Root aggregator & TCK BOM parent
├── pom.xml                                       <-- Root POM: shared dependencies & TCK properties
├── README.md                                     <-- Project overview, architecture & quickstart
├── CONTRIBUTING.md                               <-- Contribution standards & PR workflows
├── ISSUES.md                                     <-- Prioritized issue roadmap & starter guide
├── TESTING.md                                    <-- Matrix of tested scenarios, flags & troubleshooting
├── scripts/                                      <-- Helper scripts for resuming runs
└── runners/
    ├── runner-liberty/                           <-- Open Liberty runner module
    │   ├── pom.xml                               <-- Liberty Arquillian adapter & WLP lifecycle
    │   └── src/
    │       ├── main/liberty/config/server.xml    <-- Liberty server config (DefaultDataSource, features)
    │       └── test/resources/arquillian.xml     <-- Liberty managed container configuration
    ├── runner-glassfish/                         <-- GlassFish runner module
    │   ├── pom.xml                               <-- GlassFish Arquillian adapter & lifecycle
    │   └── src/test/resources/arquillian.xml     <-- GlassFish managed container configuration
    └── runner-wildfly/                           <-- WildFly runner module
        ├── pom.xml                               <-- WildFly Arquillian adapter & lifecycle
        └── src/test/resources/arquillian.xml     <-- WildFly managed container configuration
```

---

## Current Status

* **Open Liberty Module (`runners/runner-liberty`)**: **Complete & Verified**
  * Asynchronous TCK tests: `ee.jakarta.tck.data.web.async.AsyncTests` (All 3 tests passed including exceptional completion).
  * Stateful persistence tests: `ee.jakarta.tck.data.standalone.persistence.stateful.StatefulPersistenceEntityTests` (Verified persistence context & Derby data source).
  * Runtime verified: Open Liberty with `data-1.1` and embedded Apache Derby `DefaultDataSource`.
* **GlassFish Module (`runners/runner-glassfish`)**: **Integrated (Phase 2 — Partial Verification)**
  * `ee.jakarta.tck.data.core.cdi.CDITests` passed (`2/2`).
  * Optional GlassFish 8 auto-provisioning via `-Pglassfish-auto-provision` (downloads from Maven Central over HTTPS with checksum verification).
  * Derby `databaseName` scoped to `${glassfish.home}/domains/domain1/config/derbyDB`.
  * `AsyncTests`, persistence packaging, and full TCK verification are tracked in [open issues #9 and #19](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues).
* **WildFly Module (`runners/runner-wildfly`)**: **Integrated (Phase 3 — Pending Verification)**
  * WildFly managed Arquillian module integrated; EE 11 protocol alignment, datasource setup, and verification are tracked in [open issue #10](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/10).

---

## Requirements

* **JDK 17 or 21** (building `jakartaee/data` `1.1.0-SNAPSHOT` locally requires **JDK 21+**)
* **Maven 3.9+**
* **Git**
* **Jakarta Data 1.1 TCK artifacts (`jakarta.data:jakarta.data-tck:1.1.0-SNAPSHOT`)**:
  Because `1.1.0-SNAPSHOT` is under active development and not published to Maven Central, build and install it locally first:
  ```bash
  git clone https://github.com/jakartaee/data.git
  cd data
  mvn clean install -DskipTests
  ```
  *(Alternatively, override `-Djakarta.data.version=1.0.2` if targeting a released Jakarta Data 1.0 TCK build.)*
* Pre-built target runtime:
  * Open Liberty development build image (e.g. `/d/opensource/open-liberty/dev/build.image/wlp`, or auto-created by `liberty-maven-plugin`)
  * GlassFish 8 distribution (e.g. `/d/opensource/glassfish/glassfish8`)
  * WildFly distribution (e.g. `/d/opensource/wildfly/dist/target/wildfly`)

---

## Quickstart: Running TCK Tests

Select the target server runner using Maven's standard project selector (`-pl`):

### 1. Running Against Open Liberty

Run an entire TCK test class:
```bash
mvn test -pl runners/runner-liberty \
  "-Dliberty.installDirectory=/d/opensource/open-liberty/dev/build.image/wlp" \
  "-Dtest=AsyncTests"
```

Run an individual test method:
```bash
mvn test -pl runners/runner-liberty \
  "-Dliberty.installDirectory=/d/opensource/open-liberty/dev/build.image/wlp" \
  "-Dtest=AsyncTests#testAsynchronousInsertExceptionalCompletion"
```

Run persistence unit / stateful database tests:
```bash
mvn test -pl runners/runner-liberty \
  "-Dliberty.installDirectory=/d/opensource/open-liberty/dev/build.image/wlp" \
  "-Dtest=StatefulPersistenceEntityTests#testModifyPersistedEntity"
```

### 2. Running Against GlassFish

#### Option A: Auto-provision GlassFish 8 (recommended, no manual download)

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

### 3. Running Against WildFly

```bash
mvn test -pl runners/runner-wildfly \
  "-Dwildfly.home=/path/to/wildfly" \
  "-Dtest=AsyncTests"
```

### 4. Running Across All Providers

```bash
mvn test \
  "-Dliberty.installDirectory=/d/opensource/open-liberty/dev/build.image/wlp" \
  "-Dglassfish.home=/d/opensource/glassfish/glassfish8" \
  "-Dwildfly.home=/path/to/wildfly" \
  "-Dtest=AsyncTests"
```

---

## Runtime Configuration

### Open Liberty (`runners/runner-liberty`)
Configured in `runners/runner-liberty/src/main/liberty/config/server.xml`:
* **Features**: `data-1.1`, `persistence-3.2`, `cdi-4.1`, `pages-4.0`, `jndi-1.0`, `localConnector-1.0`.
* **Default Database**: Embedded Apache Derby initialized as `DefaultDataSource` in `usr/shared/resources/derby`.

### GlassFish (`runners/runner-glassfish`)
Configured in `runners/runner-glassfish/pom.xml` and `src/test/resources/arquillian.xml`:
* **Container Adapter**: OmniFish `arquillian-glassfish-server-managed` with `Servlet 6.0` protocol and `enableDerby=true`.
* **JDBC Resources**: `postBootCommands` creates `DerbyPool` (`org.apache.derby.jdbc.ClientDataSource`), `jdbc/DataTCK`, and `DefaultDataSource`.

### WildFly (`runners/runner-wildfly`)
Configured in `runners/runner-wildfly/pom.xml` and `src/test/resources/arquillian.xml`:
* **Container Adapter**: `wildfly-arquillian-container-managed` (`standalone.xml`, management port `9990`).

---

## Known Runtime Limitations

### Open Liberty Persistence 4.0 Query API Limitation
Some Jakarta Data 1.1 TCK tests use Jakarta Persistence 4.0 annotations (`jakarta.persistence.query.JakartaQuery`, `jakarta.persistence.query.NativeQuery`, `jakarta.persistence.query.QueryOptions`).

Open Liberty currently supports a beta of Jakarta Data 1.1 alongside Jakarta Persistence 3.2. Until Open Liberty provides the Jakarta Persistence 4.0 feature, tests requiring Persistence 4.0 query annotations may encounter bootstrap limitations. These should be treated as Open Liberty runtime capability limitations rather than runner failures.

---

## Contributing

Contributions are welcome! Browse [ISSUES.md](ISSUES.md) for the prioritized roadmap, or jump straight to [Open Issues](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues) and [`good first issue`](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/labels/good%20first%20issue). Please read:
* [CONTRIBUTING.md](CONTRIBUTING.md)
* [ISSUES.md](ISSUES.md)
* [TESTING.md](TESTING.md)
* [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)
* [SECURITY.md](SECURITY.md)

---

## License

This project is licensed under the **Eclipse Public License 2.0**. See [LICENSE](LICENSE) for details.

## Maintainer

**Mohan Lal** &mdash; [@mhnuk2007](https://github.com/mhnuk2007)

### Upstream Jakarta EE Contributions
* **Eclipse GlassFish 8.0.5**: Contributed the MongoDB Jakarta Data repository smoke test ([eclipse-ee4j/glassfish#26218](https://github.com/eclipse-ee4j/glassfish/pull/26218)), listed in the official [GlassFish 8.0.5 Release Notes](https://github.com/eclipse-ee4j/glassfish/releases/tag/8.0.5) and [OmniFish 8.0.5 Release Announcement](https://omnifish.ee/eclipse-glassfish-8-0-5/).

## Compare test results

After running the provider modules, run
`python3 scripts/tck_report.py` from the checkout for a side-by-side Markdown
comparison, or pass `--format csv` for spreadsheet-friendly counts. See
[Testing Guide](TESTING.md#compare-surefire-reports) for examples.
