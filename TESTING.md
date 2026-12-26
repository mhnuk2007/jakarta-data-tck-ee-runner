# Testing guide

Run runner commands from the directory containing the root `pom.xml`. Use a disposable workspace and server home. Review the [network and credential precautions](SECURITY.md#running-local-tests) first.

## Prepare the snapshot

Check `java -version` and `mvn -version`. Maven reports the JDK it actually uses. Start with Maven 3.9+ and JDK 21, then check the chosen server's requirements in the [compatibility guide](COMPATIBILITY.md).

The parent requests both `jakarta.data-api` and `jakarta.data-tck` at `1.1.0-SNAPSHOT`. A snapshot name can refer to different builds. The following [example revision](https://github.com/jakartaee/data/tree/c65e7ba49bc96ab382ac7ffc8517c02026bb0519) contains the named tests and matching Maven version. Its server results are unverified.

Start at the runner root with a free sibling directory named `data-tck-source`. The following commands work in Bash and PowerShell. Stop on any error. If the sibling already exists, use a fresh directory or a separate Git worktree to preserve changes.

```sh
git rev-parse HEAD
git clone https://github.com/jakartaee/data.git ../data-tck-source
git -C ../data-tck-source checkout --detach c65e7ba49bc96ab382ac7ffc8517c02026bb0519
git -C ../data-tck-source rev-parse HEAD
mvn -B -f ../data-tck-source/pom.xml clean install -DskipTests
mvn -B validate
```

Use the same Maven settings and local repository for both builds. Record both Git revisions. A fresh local Maven repository per investigation prevents another build from overwriting the same snapshot. If using `-Dmaven.repo.local`, pass the same absolute path to every command.

## Check environment readiness

Use the standard-library diagnostics command after preparing the snapshot and before starting a selected provider. It reads Java and Maven distribution metadata, checks for the matching local TCK/API JARs and POMs, inspects the selected server layout and database prerequisites, and briefly probes IPv4 loopback TCP ports. It does not invoke Maven or Java, download artifacts, start servers, connect to databases, or write configuration.

Bash:

```bash
python3 -B scripts/tck_diagnostics.py liberty --server-home "/path/to/test servers/wlp"
python3 -B scripts/tck_diagnostics.py glassfish --glassfish-auto-provision
python3 -B scripts/tck_diagnostics.py wildfly --local-repo "/path/to/local repository" --port http=18080
```

PowerShell:

```powershell
py -3 -B scripts/tck_diagnostics.py liberty --server-home 'D:\test servers\wlp'
py -3 -B scripts/tck_diagnostics.py glassfish --glassfish-auto-provision
py -3 -B scripts/tck_diagnostics.py wildfly --local-repo 'D:\local repository' --port management=19990
```

- With no `--server-home`, the command checks `WLP_HOME`, `GF_HOME` or `WF_HOME` for the selected provider, then the module's default target layout. A missing managed Liberty distribution, or a missing default GlassFish distribution with the auto-provision flag, is a warning. Explicit external homes must exist.
- The default local repository is `~/.m2/repository`. Pass the same repository as Maven via `--local-repo`. The command reads the checkout's default Jakarta Data version; it does not resolve Maven settings, mirrors, effective properties, or snapshot identity.
- Default ports: Liberty HTTP 9080; GlassFish HTTP 8080, admin 4848 and Derby 1527; WildFly HTTP 8080 and management 9990. Repeat `--port NAME=NUMBER` to check different ports; this only changes the diagnostic probe, not the runner or server listener settings.
- For Liberty, missing cached Derby driver JARs are a warning because Maven can resolve dependencies separately. GlassFish JDBC resources and WildFly datasource bindings require manual verification.
- `PASS` means the specific probe succeeded; `WARN` means additional manual or provisioning work may be needed; `FAIL` means a required readiness check failed. Exit 0 means no failed check (warnings may exist), 1 means at least one failed check, and 2 means CLI usage error. A free loopback port can change immediately; no check guarantees runtime or database compatibility. Verify the effective Maven JDK separately.

Run the synthetic tests with:

```sh
python3 -B -m unittest discover -s scripts -p 'test_tck_diagnostics.py'
```

On Windows, use `py -3` in place of `python3`. The fixtures test native launcher discovery, missing tools and artifacts, paths with spaces, occupied ports, selected-provider isolation, and read-only behavior without a server installation.

## Select tests

Choose a module with `-pl`. Surefire scans `jakarta.data:jakarta.data-tck`. Use `-Dtest=ClassName` or `-Dtest=ClassName#methodName`. Quote each entire property argument in PowerShell. The parent supplies the JUnit tag expression `web & persistence` through `includedTests`. Both tags must match. The [upstream annotations](https://github.com/jakartaee/data/tree/c65e7ba49bc96ab382ac7ffc8517c02026bb0519/tck/src/main/java/ee/jakarta/tck/data/framework/junit/anno) can contribute several tags to a class.

The examples below are selections to try. See the [matrix](COMPATIBILITY.md) for recorded outcomes. Use one server at a time on a shared host.

### Open Liberty

Use a dedicated installation that provides `data-1.1`. Look for that feature in the server start message `CWWKF0012I`. The runner copies Derby drivers into shared resources.

```bash
export WLP_HOME="/path/to/wlp"
mvn -B test -pl runners/runner-liberty "-Dliberty.installDirectory=$WLP_HOME" "-Dtest=AsyncTests"
mvn -B test -pl runners/runner-liberty "-Dliberty.installDirectory=$WLP_HOME" "-Dtest=StatefulPersistenceEntityTests#testModifyPersistedEntity"
```

```powershell
$env:WLP_HOME = 'D:\test-servers\wlp'
mvn -B test -pl runners/runner-liberty "-Dliberty.installDirectory=$env:WLP_HOME" "-Dtest=AsyncTests#testAsynchronousInsertExceptionalCompletion"
```

### GlassFish

Choose either the optional distribution profile or a dedicated external GlassFish 8 installation. The auto-provision profile unpacks under `runners/runner-glassfish/target/`. A repeated run can encounter existing JDBC resources. See [#19](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/19).

```sh
mvn -B test -pl runners/runner-glassfish -Pglassfish-auto-provision "-Dtest=CDITests"
```

```bash
export GF_HOME="/path/to/glassfish8"
mvn -B test -pl runners/runner-glassfish "-Dglassfish.home=$GF_HOME" "-Dtest=CDITests"
```

```powershell
$env:GF_HOME = 'D:\test-servers\glassfish8'
mvn -B test -pl runners/runner-glassfish "-Dglassfish.home=$env:GF_HOME" "-Dtest=CDITests"
```

To investigate the injection failure, substitute `"-Dtest=AsyncTests"` and inspect the exported WAR. Check deployment, datasource and version evidence separately.

### WildFly

Supply a dedicated distribution with `standalone.xml`. Check the management endpoint and default datasource first. The following run is experimental under [#10](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/10).

```bash
export WF_HOME="/path/to/wildfly"
mvn -B test -pl runners/runner-wildfly "-Dwildfly.home=$WF_HOME" "-Dtest=AsyncTests"
```

```powershell
$env:WF_HOME = 'D:\test-servers\wildfly'
mvn -B test -pl runners/runner-wildfly "-Dwildfly.home=$env:WF_HOME" "-Dtest=AsyncTests"
```

### Cross-provider execution

Use a fresh runner checkout or privately archive and move previous report directories before a new comparison. Set all three paths above in the same shell. [Maven fail-at-end](https://maven.apache.org/guides/mini/guide-multiple-modules.html) lets independent modules continue after a failure. Full provider validation of this procedure is tracked in [#40](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/40). Avoid parallel execution because GlassFish and WildFly both target port 8080.

```bash
mvn -B --fail-at-end test "-Dliberty.installDirectory=$WLP_HOME" "-Dglassfish.home=$GF_HOME" "-Dwildfly.home=$WF_HOME" "-Dtest=AsyncTests"
result=$?
echo "Maven exit code $result"
```

```powershell
mvn -B --fail-at-end test "-Dliberty.installDirectory=$env:WLP_HOME" "-Dglassfish.home=$env:GF_HOME" "-Dwildfly.home=$env:WF_HOME" "-Dtest=AsyncTests"
$result = $LASTEXITCODE
Write-Output "Maven exit code $result"
```

Preserve this status in automation. Check the reactor summary for modules that never ran. A report command can succeed even if Maven failed.

### Optional container credentials

The parent maps `TCK_USERNAME` and `TCK_PASSWORD` into Surefire properties. Leave both unset unless needed. Use a secret manager or a private shell prompt. Keep secrets out of arguments, screenshots and logs. See [Security](SECURITY.md).

## Resuming interrupted runs

Until [#8](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/8) is resolved, rerun a specific module and selection with Maven after saving earlier evidence. The current helper reads root-level reports, treats suites with zero failures and errors as complete and invokes `clean verify`. A skipped or partial suite can therefore be misclassified. Its validator writes example XML under the root `target/`. Use a disposable checkout for that validator.

To inspect the generated command without invoking Maven, use PowerShell.

```powershell
./scripts/continue-run.ps1 -Test "ee.jakarta.tck.data.web.async.AsyncTests,ee.jakarta.tck.data.core.cdi.CDITests" -DryRun
```

## Compare Surefire reports

Use trusted local XML from the same selection. The reporter uses only the Python standard library.

```bash
python3 scripts/tck_report.py
python3 scripts/tck_report.py --format csv
python3 scripts/tck_report.py --view case
python3 scripts/tck_report.py --view case --format csv
python3 -B -m unittest discover -s scripts -p 'test_tck_report.py'
```

```powershell
py -3 scripts/tck_report.py
py -3 scripts/tck_report.py --format csv
py -3 scripts/tck_report.py --view case
py -3 scripts/tck_report.py --view case --format csv
py -3 -B -m unittest discover -s scripts -p 'test_tck_report.py'
```

Pass `--root /path/to/checkout` to read a different checkout. The script sums every `TEST-*.xml` with the same suite name per provider under `runners/runner-*/target/surefire-reports/`.

| Observation | Interpretation |
| --- | --- |
| `Same` | Equal pass, fail, error and skip counts on all providers. Use `--view case` to compare individual test identities. |
| `Different` | At least two observed count tuples differ. Check revisions and selection first. |
| `Missing data` or a dash | At least one provider lacks a report. Other observed results can still differ. |
| Exit code 2 | No reports, no test cases in case view, invalid input or argument error. Inspect the diagnostic. |
| Exit code 0 | Report generation succeeded. The tests may still have failed. |

For example, if Liberty and WildFly fail method `a` while GlassFish fails method `b`, all three can report `1 / 1 / 0 / 0`. The default class view labels this `Same` in both Markdown and CSV. Use `--view case` to identify the different failing methods. The case view compares suite, test class and full test name (including parameterized invocations). It distinguishes pass, fail, error, skip, missing, ambiguous duplicates and incomplete details. Count-only reports with nonzero totals are marked incomplete. If all reports contain zero tests and no case details, the case view exits with a diagnostic; use the default class view to inspect counts.

If all tests were skipped, the pass count is zero. Repeated files can inflate totals. Run identity checks are planned in [#38](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/38).

### Report input and CSV protection

Each XML report must be a regular file no larger than 16 MiB. The reporter rejects symbolic links and, where Python can detect them, directory junctions at the checkout root, along the path to each report, or at the report itself. It rejects DTD and entity declarations but accepts literal declaration text in CDATA and comments.

To prevent spreadsheet formula injection, both CSV views prefix names with an apostrophe if the first non-whitespace character is `=`, `+`, `-` or `@`, or if the leading whitespace contains a tab, carriage return or newline.

## Diagnosing & Reporting Failures

Start with [troubleshooting](TROUBLESHOOTING.md). Record both Git revisions, the sanitized command, OS, JDK, Maven, server build, database, selected tags and methods, module status and counts. Include only reviewed excerpts showing the earliest relevant error. Use the [issue forms](https://github.com/mhnuk2007/jakarta-data-tck-ee-runner/issues/new/choose) for public triage and the [private reporting channel](SECURITY.md) for security concerns.
