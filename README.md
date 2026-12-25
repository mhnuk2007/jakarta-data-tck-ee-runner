# Jakarta Data TCK Multi-Provider Runner

[![Reactor CI](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/actions/workflows/ci.yml)

Run a Jakarta Data Technology Compatibility Kit (TCK) test against a Jakarta EE server without rebuilding the server repository. Maven selects the runner module and Arquillian manages the deployment. The local report compares test counts across servers.

This independent developer tool helps reproduce failures. Selected test results do not establish Jakarta EE certification.

## Current status

| Runner | Recorded evidence | What still needs checking |
| --- | --- | --- |
| Open Liberty | Three `AsyncTests` passed and a stateful persistence scenario ran with embedded Derby | Wider coverage, especially tests using Persistence 4.0 query annotations |
| GlassFish | Two `CDITests` passed. [Optional provisioning](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/pull/32) is available. | All three async tests hit injection errors in the run reported in [#19](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/19) |
| WildFly | The managed module compiled | Runtime deployment, datasource and smoke results in [#10](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/10) |

The [compatibility matrix](COMPATIBILITY.md) distinguishes configuration from historical observations. No shared full-suite pass has been established.

## Quick start

Use Git, Maven 3.9+ and a JDK supported by the selected server. Start with JDK 21 for the default setup. Follow the [snapshot setup](TESTING.md#prepare-the-snapshot) to install the matching Jakarta Data API and TCK locally.

From the runner repository root, try the GlassFish CDI selection. This profile downloads the distribution into the module build directory. Use an isolated test host with the required ports available.

```sh
mvn -B validate
mvn -B test -pl runners/runner-glassfish -Pglassfish-auto-provision "-Dtest=CDITests"
```

Look for the selected class and actual case counts in `runners/runner-glassfish/target/surefire-reports/`. A successful validation step alone only checks the Maven project model.

For an existing **disposable** Liberty installation with `data-1.1`, replace the example path and select a single method.

```sh
mvn -B test -pl runners/runner-liberty "-Dliberty.installDirectory=/path/to/wlp" "-Dtest=AsyncTests#testAsynchronousInsertExceptionalCompletion"
```

The Liberty runner writes into the supplied installation and its HTTP endpoint currently uses a wildcard host. Read the [isolation precautions](SECURITY.md#running-local-tests) before starting it.

## Compare test results

Run `python3 scripts/tck_report.py` for Markdown or append `--format csv` for CSV. On Windows use `py -3` in place of `python3`. The script reads existing reports. **Same** means equal class totals. Different methods may have failed. Use `python3 scripts/tck_report.py --view case` (optionally with `--format csv`) to compare individual test outcomes. Inconsistent suite counts qualify affected comparisons as incomplete. See [report interpretation](TESTING.md#compare-surefire-reports) before drawing conclusions.

## Documentation

| Goal | Guide |
| --- | --- |
| Run one test, a method or a cross-server comparison | [Testing](TESTING.md) |
| Diagnose missing tests, deployment failures or Windows path issues | [Troubleshooting](TROUBLESHOOTING.md) |
| Trace Maven configuration, deployment and report paths | [Architecture](ARCHITECTURE.md) |
| Pick up a task or propose a change | [Issue guide](ISSUES.md) · [Contributing](CONTRIBUTING.md) · [Code of conduct](CODE_OF_CONDUCT.md) |
| Review planned work and design proposals | [Roadmap](ROADMAP.md) · [Proposed decisions](docs/adr/README.md) |
| Review changes or report a security concern | [Changelog](CHANGELOG.md) · [Security policy](SECURITY.md) |

## License

This project is licensed under the **Eclipse Public License 2.0**. See [LICENSE](LICENSE) for details.

## Maintainer

**Mohan Lal** &mdash; [@mhnuk2007](https://github.com/mhnuk2007)

### Upstream Jakarta EE Contributions

* **Eclipse GlassFish 8.0.5** — Contributed the MongoDB Jakarta Data repository smoke test ([eclipse-ee4j/glassfish#26218](https://github.com/eclipse-ee4j/glassfish/pull/26218)), listed in the official [GlassFish 8.0.5 Release Notes](https://github.com/eclipse-ee4j/glassfish/releases/tag/8.0.5) and [OmniFish 8.0.5 Release Announcement](https://omnifish.ee/eclipse-glassfish-8-0-5/).
