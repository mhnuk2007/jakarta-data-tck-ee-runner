import csv
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tck_report import load_reports, render_csv, render_markdown, status


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_csv_neutralizes_spreadsheet_prefixes_in_both_views(self):
        for name in ("=1+1", " +2", "-3", "@name", "  \ttext", " \rtext", "\ntext"):
            output = render_csv({name: {"liberty": (1, 0, 0, 0)}})
            row = next(csv.DictReader(io.StringIO(output, newline="")))
            self.assertEqual(row["Test class"], "'" + name)
            self.write_cases("liberty", [(name, None)], file="TEST-input.xml")
            self.assertEqual(self.case_csv()[0]["Test case"], "'" + name)

    def test_multiline_class_stays_in_one_markdown_row(self):
        self.write("liberty", "one&#13;two&#10;three", tests=1, file="TEST-input.xml")
        self.assertIn("| one two three |", render_markdown(load_reports(self.root)))

    def report_path(self):
        folder = self.root / "runners/runner-liberty/target/surefire-reports"
        folder.mkdir(parents=True, exist_ok=True)
        return folder / "TEST-input.xml"

    def test_accepts_declaration_text_in_both_views(self):
        path = self.report_path()
        text = '<!DOCTYPE html> <!ENTITY label "sample">'
        for output in (f"<![CDATA[{text}]]>", f"<!-- {text} -->", f"<?log {text}?>"):
            with self.subTest(output=output):
                path.write_text(
                    '<testsuite name="tck.Sample" tests="1"><testcase name="method">'
                    f'<system-out>{output}</system-out></testcase></testsuite>',
                    encoding="utf-8",
                )
                self.assertEqual(load_reports(self.root)["tck.Sample"]["liberty"], (1, 0, 0, 0))
                self.assertEqual(self.case_csv()[0]["Open Liberty"], "pass")

    def test_rejects_declarations_in_both_views(self):
        from tck_report import load_case_reports
        path = self.report_path()
        for encoding in ("utf-8", "utf-16"):
            for xml in (
                '<!DOCTYPE testsuite><testsuite name="sample" tests="1"/>',
                '<!DOCTYPE testsuite [<!ENTITY label "sample">]>'
                '<testsuite name="&label;" tests="1"/>',
            ):
                with self.subTest(encoding=encoding, xml=xml):
                    path.write_bytes(xml.encode(encoding))
                    for load in (load_reports, load_case_reports):
                        with self.assertRaisesRegex(ValueError, "declaration"):
                            load(self.root)

    def test_report_size_boundary(self):
        from unittest.mock import patch
        path = self.report_path()
        data = b'<testsuite name="normal" tests="1"/>'
        with patch("tck_report.MAX_REPORT_BYTES", len(data), create=True):
            path.write_bytes(data)
            self.assertIn("normal", load_reports(self.root))
            path.write_bytes(data + b" ")
            with self.assertRaisesRegex(ValueError, "size"):
                load_reports(self.root)

    def test_rejects_linked_report_and_directory(self):
        path = self.report_path()
        other = self.root / "other"
        other.mkdir()
        target = other / path.name
        target.write_bytes(b'<testsuite name="other" tests="1"/>')
        try:
            path.symlink_to(target)
        except OSError as exc:
            self.skipTest(str(exc))
        with self.assertRaisesRegex(ValueError, "link"):
            load_reports(self.root)
        path.unlink()
        path.parent.rmdir()
        path.parent.symlink_to(other, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "link"):
            load_reports(self.root)

    def test_bad_count_does_not_echo_input(self):
        self.write("liberty", "valid", tests="private-value")
        with self.assertRaises(ValueError) as caught:
            load_reports(self.root)
        self.assertNotIn("private-value", str(caught.exception))

    def write(self, provider, name, *, tests, failures=0, errors=0, skipped=0, file=None):
        folder = self.root / "runners" / f"runner-{provider}" / "target" / "surefire-reports"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / (file or f"TEST-{name}.xml")).write_text(
            f'<testsuite name="{name}" tests="{tests}" failures="{failures}" '
            f'errors="{errors}" skipped="{skipped}"/>', encoding="utf-8"
        )

    def test_counts_and_differences(self):
        self.write("liberty", "tck.Sample", tests=4, failures=1, skipped=1)
        self.write("glassfish", "tck.Sample", tests=4)
        self.write("wildfly", "tck.Sample", tests=4, errors=1)
        reports = load_reports(self.root)
        rows = list(csv.DictReader(io.StringIO(render_csv(reports))))
        self.assertEqual(rows[0]["Open Liberty pass"], "2")
        self.assertEqual(rows[0]["WildFly error"], "1")
        self.assertEqual(rows[0]["Comparison"], "Different")
        self.assertIn("**Different**", render_markdown(reports))

    def test_absence_is_not_zero_and_files_aggregate(self):
        self.write("liberty", "tck.Sample", tests=2)
        self.write("liberty", "tck.Sample", tests=3, file="TEST-repeated.xml")
        reports = load_reports(self.root)
        row = next(csv.DictReader(io.StringIO(render_csv(reports))))
        self.assertEqual(row["Open Liberty pass"], "5")
        self.assertEqual(row["GlassFish pass"], "")
        self.assertEqual(row["Comparison"], "Missing data")

    def test_invalid_counts_raise_with_file(self):
        self.write("liberty", "tck.Bad", tests=1, failures=2)
        with self.assertRaisesRegex(ValueError, r"TEST-tck\.Bad\.xml"):
            load_reports(self.root)

    def test_cli_requires_at_least_one_report(self):
        command = [sys.executable, str(Path(__file__).with_name("tck_report.py")),
                   "--root", str(self.root)]
        missing = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(missing.returncode, 2)
        self.assertIn("No Surefire reports", missing.stderr)
        self.write("liberty", "tck.Sample", tests=2)
        result = subprocess.run(command + ["--format", "csv"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("tck.Sample", result.stdout)

    def test_status_notices_differences_with_missing_data(self):
        self.assertEqual(status([(1, 0, 0, 0), (0, 1, 0, 0), None]),
                         "Different; missing data")
        self.assertEqual(status([(1, 0, 0, 0)] * 3), "Same")

    def write_cases(self, provider, cases, *, total=None, file="TEST-cases.xml"):
        from xml.etree import ElementTree as ET
        suite = ET.Element("testsuite", name="tck.Sample", tests=str(len(cases) if total is None else total),
                           failures=str(sum(outcome == "failure" for _, outcome in cases)),
                           errors=str(sum(outcome == "error" for _, outcome in cases)),
                           skipped=str(sum(outcome == "skipped" for _, outcome in cases)))
        for name, outcome in cases:
            case = ET.SubElement(suite, "testcase", name=name, classname="tck.Sample")
            if outcome:
                ET.SubElement(case, outcome)
        folder = self.root / "runners" / f"runner-{provider}" / "target" / "surefire-reports"
        folder.mkdir(parents=True, exist_ok=True)
        ET.ElementTree(suite).write(folder / file, encoding="utf-8")

    def case_csv(self):
        from tck_report import load_case_reports, render_cases
        return list(csv.DictReader(io.StringIO(render_cases(*load_case_reports(self.root), "csv"))))

    def test_equal_totals_different_cases(self):
        self.write_cases("liberty", [("method[1]", "failure"), ("method[2]", None)])
        self.write_cases("glassfish", [("method[1]", None), ("method[2]", "failure")])
        self.write_cases("wildfly", [("method[1]", None), ("method[2]", "failure")])
        self.assertEqual(next(csv.DictReader(io.StringIO(render_csv(load_reports(self.root)))))["Comparison"], "Same")
        rows = self.case_csv()
        self.assertEqual([r["Test case"] for r in rows], ["method[1]", "method[2]"])
        self.assertEqual([r["Comparison"] for r in rows], ["Different", "Different"])
        self.assertEqual(rows[0]["Open Liberty"], "fail")

    def test_duplicate_missing_skipped_and_incomplete(self):
        self.write_cases("liberty", [("a", "skipped"), ("b", None)])
        self.write_cases("liberty", [("b", None)], file="TEST-repeat.xml")
        self.write_cases("glassfish", [("b", "error")])
        self.write("wildfly", "tck.Sample", tests=2)
        a, b, summary = self.case_csv()
        self.assertEqual([a[p] for p in ("Open Liberty", "GlassFish", "WildFly")],
                         ["skip", "missing", "incomplete"])
        self.assertEqual(b["Open Liberty"], "ambiguous")
        self.assertEqual(b["GlassFish"], "error")
        self.assertEqual(summary["Comparison"], "Incomplete data")

    def test_case_cli_markdown_and_csv(self):
        self.write_cases("liberty", [("=SUM(1|2)", None)])
        command = [sys.executable, str(Path(__file__).with_name("tck_report.py")),
                   "--root", str(self.root), "--view", "case"]
        md = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(md.returncode, 0, md.stderr)
        self.assertIn("=SUM(1&#124;2)", md.stdout)
        result = subprocess.run(command + ["--format", "csv"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(next(csv.DictReader(io.StringIO(result.stdout)))["Test case"], "'=SUM(1|2)")

    def test_case_markdown_highlights_differences(self):
        self.write_cases("liberty", [("method", "failure")])
        self.write_cases("glassfish", [("method", None)])
        from tck_report import load_case_reports, render_cases
        reports = load_case_reports(self.root)
        self.assertIn("**Different; Missing data**", render_cases(*reports, "markdown"))
        self.assertEqual(self.case_csv()[0]["Comparison"], "Different; Missing data")

    def test_case_cli_zero_tests_has_clear_diagnostic(self):
        self.write("liberty", "tck.Empty", tests=0)
        command = [sys.executable, str(Path(__file__).with_name("tck_report.py")),
                   "--root", str(self.root)]
        for fmt in ("markdown", "csv"):
            with self.subTest(format=fmt):
                result = subprocess.run(command + ["--view", "case", "--format", fmt],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 2)
                self.assertIn("No test cases in Surefire reports", result.stderr)
                self.assertEqual(result.stdout, "")
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("tck.Empty", result.stdout)

    def test_case_cli_counts_only_still_reports_incomplete(self):
        self.write("liberty", "tck.Sample", tests=2)
        command = [sys.executable, str(Path(__file__).with_name("tck_report.py")),
                   "--root", str(self.root), "--view", "case"]
        for fmt in ("markdown", "csv"):
            with self.subTest(format=fmt):
                result = subprocess.run(command + ["--format", fmt],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("Incomplete data", result.stdout)

    def test_contradictory_counts_qualify_case_comparison(self):
        from xml.etree import ElementTree as ET
        from tck_report import load_case_reports, render_cases
        for provider in ("liberty", "glassfish", "wildfly"):
            self.write_cases(provider, [("method", None)])
        path = (self.root / "runners" / "runner-liberty" / "target"
                / "surefire-reports" / "TEST-cases.xml")
        tree = ET.parse(path)
        tree.getroot().set("failures", "1")
        tree.write(path, encoding="utf-8")
        rows = self.case_csv()
        self.assertEqual([rows[0][p] for p in ("Open Liberty", "GlassFish", "WildFly")],
                         ["pass", "pass", "pass"])
        self.assertEqual(rows[0]["Comparison"], "Incomplete data")
        self.assertEqual(rows[1]["Comparison"], "Incomplete data")
        md = render_cases(*load_case_reports(self.root), "markdown")
        self.assertIn("| method | pass | pass | pass | Incomplete data |", md)

    def test_incomplete_counts_preserve_observed_differences(self):
        from tck_report import load_case_reports, render_cases
        self.write_cases("liberty", [("method", "failure")], total=2)
        self.write_cases("glassfish", [("method", None)])
        self.write_cases("wildfly", [("method", None)])
        self.assertEqual(self.case_csv()[0]["Comparison"], "Different; Incomplete data")
        md = render_cases(*load_case_reports(self.root), "markdown")
        self.assertIn("**Different; Incomplete data**", md)
