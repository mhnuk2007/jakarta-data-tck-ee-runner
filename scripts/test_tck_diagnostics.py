import contextlib
import io
import os
from pathlib import Path
import socket
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import tck_diagnostics as d


class DiagnosticsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='tck with spaces ')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / 'local repo'
        (self.root / 'pom.xml').write_text('<project xmlns="http://maven.apache.org/POM/4.0.0"><properties><jakarta.data.version>1.1.0-SNAPSHOT</jakarta.data.version></properties></project>')
        self.env = patch.dict(os.environ)
        self.env.start()
        self.addCleanup(self.env.stop)
        for name in ('JAVA_HOME', 'WLP_HOME', 'GF_HOME', 'WF_HOME'):
            os.environ.pop(name, None)

    def test_missing_tools(self):
        with patch.object(d, 'executable', return_value=None):
            self.assertEqual([c.status for c in d.tool_checks()], ['FAIL', 'FAIL'])

    def test_artifacts_and_spaces(self):
        self.assertEqual([c.status for c in d.artifact_checks(self.root, self.repo)], ['FAIL', 'FAIL'])
        for artifact in ('jakarta.data-api', 'jakarta.data-tck'):
            folder = self.repo / 'jakarta' / 'data' / artifact / '1.1.0-SNAPSHOT'
            folder.mkdir(parents=True)
            for ext in ('jar', 'pom'):
                (folder / f'{artifact}-1.1.0-SNAPSHOT.{ext}').touch()
        self.assertEqual([c.status for c in d.artifact_checks(self.root, self.repo)], ['PASS', 'PASS'])

    def test_glassfish_auto_provision(self):
        self.assertEqual(d.server_check(self.root, 'glassfish', None, False).status, 'FAIL')
        before = sorted(self.root.rglob('*'))
        self.assertEqual(d.server_check(self.root, 'glassfish', None, True).status, 'WARN')
        self.assertEqual(before, sorted(self.root.rglob('*')))

    def test_server_environment_and_override(self):
        home = self.root / 'server with spaces'
        (home / 'bin').mkdir(parents=True)
        (home / 'bin/asadmin.bat').touch()
        os.environ['GF_HOME'] = str(home)
        self.assertEqual(d.server_check(self.root, 'glassfish', None, False).status, 'PASS')
        self.assertEqual(d.server_check(self.root, 'glassfish', self.root / 'missing', True).status, 'FAIL')

    def test_occupied_port(self):
        with socket.socket() as listener:
            listener.bind(('127.0.0.1', 0))
            listener.listen()
            port = listener.getsockname()[1]
            self.assertEqual(d.port_check('http', port).status, 'FAIL')
        self.assertEqual(d.port_check('http', port).status, 'PASS')

    def test_selected_ports_only(self):
        with patch.object(d, 'tool_checks', return_value=[]), patch.object(d, 'port_check') as probe:
            list(d.diagnose(self.root, 'liberty', self.repo, overrides={'http': 19080}))
            probe.assert_called_once_with('http', 19080)

    def test_windows_launcher_discovery_fixture(self):
        # Mock platform selection only; this is not a native Windows test.
        with patch.object(d.os, 'name', 'nt'), patch.object(d, 'Path', return_value=self.root), patch.object(d.shutil, 'which', return_value='mvn.cmd') as which:
            self.assertEqual(d.executable('mvn'), self.root.resolve())
            which.assert_called_once_with('mvn.cmd')

    def test_versions_and_redaction(self):
        (self.root / 'release').write_text('JAVA_VERSION="21.0.2+13"\nSECRET="private"\n')
        self.assertEqual(d.java_version(self.root), '21.0.2')
        (self.root / 'lib').mkdir()
        with zipfile.ZipFile(self.root / 'lib/maven-core-3.9.9.jar', 'w') as archive:
            archive.writestr('META-INF/maven/org.apache.maven/maven-core/pom.properties', 'version=3.9.9\nsecret=private')
        self.assertEqual(d.maven_version(self.root), '3.9.9')
        self.assertIsNone(d.version_number('private token'))

    def test_native_launcher_discovery_and_versions(self):
        java_home = self.root / 'jdk with spaces'
        maven_home = self.root / 'maven with spaces'
        for home in (java_home, maven_home):
            (home / 'bin').mkdir(parents=True)
        for name in ('java', 'javac'):
            launcher = java_home / 'bin' / (name + ('.exe' if os.name == 'nt' else ''))
            launcher.touch()
            launcher.chmod(0o755)
        launcher = maven_home / 'bin' / ('mvn.cmd' if os.name == 'nt' else 'mvn')
        launcher.touch()
        launcher.chmod(0o755)
        (java_home / 'release').write_text('JAVA_VERSION="21.0.2"\n')
        (maven_home / 'lib').mkdir()
        with zipfile.ZipFile(maven_home / 'lib/maven-core-3.9.9.jar', 'w') as archive:
            archive.writestr('META-INF/maven/org.apache.maven/maven-core/pom.properties', 'version=3.9.9\n')
        with patch.dict(os.environ, {'JAVA_HOME': str(java_home),
                                     'PATH': str(maven_home / 'bin'),
                                     'PATHEXT': '.COM;.EXE;.BAT;.CMD'}):
            self.assertEqual(d.executable('mvn'), launcher.resolve())
            self.assertEqual([c.status for c in d.tool_checks()], ['PASS', 'PASS'])
            (java_home / 'release').write_text('JAVA_VERSION="17.0.1"\n')
            launcher.unlink()
            self.assertEqual([c.status for c in d.tool_checks()], ['FAIL', 'FAIL'])

    def test_invalid_explicit_java_home_does_not_search_path(self):
        with patch.object(d.shutil, 'which') as which:
            self.assertIsNone(d.executable('java', self.root / 'missing'))
            which.assert_not_called()

    def test_database_checks_only_selected_provider(self):
        pom = self.root / 'runners/runner-liberty/pom.xml'
        pom.parent.mkdir(parents=True)
        pom.write_text('<project><properties><derby.version>10.17.1.0</derby.version></properties></project>')
        self.assertEqual(d.database_check(self.root, 'liberty', self.repo).status, 'WARN')
        for name in ('derby', 'derbytools', 'derbyshared'):
            folder = self.repo / 'org/apache/derby' / name / '10.17.1.0'
            folder.mkdir(parents=True)
            (folder / f'{name}-10.17.1.0.jar').touch()
        self.assertEqual(d.database_check(self.root, 'liberty', self.repo).status, 'PASS')
        with patch.object(d.ET, 'parse') as parse:
            self.assertEqual(d.database_check(self.root, 'glassfish', self.repo).status, 'WARN')
            self.assertEqual(d.database_check(self.root, 'wildfly', self.repo).status, 'WARN')
            parse.assert_not_called()

    def test_overlapping_ports_are_not_reported_available(self):
        with patch.object(d, 'tool_checks', return_value=[]), patch.object(d, 'port_check') as probe:
            results = list(d.diagnose(self.root, 'wildfly', self.repo, overrides={'management': 8080}))
        self.assertEqual([(c.name, c.status) for c in results if c.name.startswith('Port')],
                         [('Port http', 'FAIL'), ('Port management', 'FAIL')])
        probe.assert_not_called()

    def test_diagnostics_leave_fixture_and_secret_unchanged(self):
        before = sorted(self.root.rglob('*'))
        os.environ['TCK_PASSWORD'] = 'synthetic-secret-value'
        with patch.object(d, 'tool_checks', return_value=[]), \
                patch.object(d, 'port_check', return_value=d.Check('PASS', 'Port', 'safe')), \
                contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(d.main(['liberty', '--root', str(self.root),
                                     '--local-repo', str(self.repo)]), 1)
        self.assertEqual(before, sorted(self.root.rglob('*')))
        self.assertNotIn('synthetic-secret-value', output.getvalue())
        self.assertNotIn(str(self.root), output.getvalue())

    def test_exit_codes_and_no_secret_output(self):
        os.environ['TCK_PASSWORD'] = 'do-not-print-this'
        for status, expected in [('PASS', 0), ('WARN', 0), ('FAIL', 1)]:
            with patch.object(d, 'diagnose', return_value=[d.Check(status, 'test', 'safe')]), contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(d.main(['liberty']), expected)
                self.assertNotIn(os.environ['TCK_PASSWORD'], output.getvalue())
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
            d.main(['liberty', '--port', 'admin=4848'])
        self.assertEqual(error.exception.code, 2)


if __name__ == '__main__':
    unittest.main()
