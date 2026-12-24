"""Read-only environment readiness checks for a single TCK provider."""
import argparse
from dataclasses import dataclass
import os
from pathlib import Path
import re
import shutil
import socket
import zipfile
import xml.etree.ElementTree as ET


PORTS = {'liberty': {'http': 9080},
         'glassfish': {'http': 8080, 'admin': 4848, 'derby': 1527},
         'wildfly': {'http': 8080, 'management': 9990}}
HOMES = {'liberty': ('WLP_HOME', 'liberty/wlp', 'bin/server'),
         'glassfish': ('GF_HOME', 'glassfish8', 'bin/asadmin'),
         'wildfly': ('WF_HOME', 'wildfly', 'standalone/configuration/standalone.xml')}


@dataclass(frozen=True)
class Check:
    status: str
    name: str
    message: str


def executable(name, directory=None):
    """Find native executables and Windows launchers without executing them."""
    names = (name + '.cmd', name + '.exe', name + '.bat', name) if os.name == 'nt' else (name,)
    for candidate in names:
        # An explicit JAVA_HOME must not fall back to the current directory or PATH.
        if directory is not None:
            path = directory / candidate
            found = path if path.is_file() and os.access(path, os.X_OK) else None
        else:
            found = shutil.which(candidate)
        if found:
            return Path(found).resolve()
    return None


def version_number(value):
    match = re.fullmatch(r'(\d{1,4}(?:\.\d{1,4}){0,3})(?:[-+_][A-Za-z0-9.+_-]{1,80})?', value)
    return match.group(1) if match else None


def java_version(home):
    try:
        with (home / 'release').open(encoding='utf-8') as stream:
            for line in stream:
                match = re.fullmatch(r'JAVA_VERSION="([^"\n]+)"\s*', line)
                if match:
                    return version_number(match.group(1))
    except (OSError, UnicodeError):
        pass
    return None


def maven_version(home):
    # Read the distribution's own metadata, not launcher output or settings.
    try:
        jars = sorted((home / 'lib').glob('maven-core-*.jar'))
        if len(jars) != 1:
            return None
        with zipfile.ZipFile(jars[0]) as archive:
            with archive.open('META-INF/maven/org.apache.maven/maven-core/pom.properties') as stream:
                data = stream.read(4097)
        if len(data) > 4096:
            return None
        for line in data.decode('utf-8').splitlines():
            if line.startswith('version='):
                return version_number(line[8:])
    except (OSError, ValueError, KeyError, zipfile.BadZipFile):
        pass
    return None


def tool_checks():
    java_home = os.environ.get('JAVA_HOME')
    java = executable('java', Path(java_home) / 'bin' if java_home else None)
    if not java:
        yield Check('FAIL', 'Java', 'Install JDK 21 and correct JAVA_HOME or PATH.')
    else:
        home = Path(java_home) if java_home else java.parent.parent
        version = java_version(home)
        if not executable('javac', home / 'bin'):
            yield Check('FAIL', 'Java', 'Select a full JDK with javac.')
        elif version is None:
            yield Check('WARN', 'Java', 'Version unavailable; verify JDK 21 manually.')
        elif int(version.split('.')[0]) < 21:
            yield Check('FAIL', 'Java', f'JDK {version}; select JDK 21 or newer.')
        else:
            yield Check('PASS', 'Java', f'JDK {version} detected from release metadata.')
    mvn = executable('mvn')
    if not mvn:
        yield Check('FAIL', 'Maven', 'Install Maven 3.9+ and add its bin directory to PATH.')
    else:
        version = maven_version(mvn.parent.parent)
        if version is None:
            yield Check('WARN', 'Maven', 'Launcher found; verify Maven 3.9+ and its effective JDK manually.')
        elif tuple(map(int, version.split('.')[:2])) < (3, 9):
            yield Check('FAIL', 'Maven', f'Maven {version}; upgrade to 3.9 or newer.')
        else:
            yield Check('PASS', 'Maven', f'Maven {version} detected from distribution metadata; verify effective JDK separately.')


def artifact_checks(root, repository):
    try:
        version = ET.parse(root / 'pom.xml').findtext('{*}properties/{*}jakarta.data.version')
        if not version or not re.fullmatch(r'[0-9][A-Za-z0-9._-]{0,79}', version):
            raise ValueError
    except (OSError, ET.ParseError, ValueError):
        yield Check('FAIL', 'Parent POM', 'Use --root with a valid runner checkout.')
        return
    for artifact in ('jakarta.data-api', 'jakarta.data-tck'):
        directory = repository / 'jakarta' / 'data' / artifact / version
        if all((directory / f'{artifact}-{version}.{ext}').is_file() for ext in ('jar', 'pom')):
            yield Check('PASS', artifact, 'Local JAR and POM found.')
        else:
            yield Check('FAIL', artifact, 'Install the matching Jakarta Data snapshot into the selected local repository.')


def server_check(root, provider, override, auto_provision):
    env, default, marker = HOMES[provider]
    explicit = override is not None or bool(os.environ.get(env))
    home = override or (Path(os.environ[env]) if os.environ.get(env) else
                        root / 'runners' / f'runner-{provider}' / 'target' / default)
    suffixes = ('', '.bat', '.cmd') if provider != 'wildfly' else ('',)
    if home.is_dir() and any((home / (marker + suffix)).is_file() for suffix in suffixes):
        return Check('PASS', 'Server', 'Selected distribution layout found.')
    if not home.exists() and ((provider == 'glassfish' and auto_provision and not explicit) or
                              (provider == 'liberty' and not explicit)):
        return Check('WARN', 'Server', 'Managed distribution absent; provision separately before running tests.')
    return Check('FAIL', 'Server', f'Check the selected distribution layout; set --server-home or {env}.')


def database_check(root, provider, repository):
    if provider == 'liberty':
        # The runner copies these dependencies into its embedded Derby resources.
        try:
            pom = root / 'runners/runner-liberty/pom.xml'
            version = ET.parse(pom).findtext('{*}properties/{*}derby.version')
            if not version or not re.fullmatch(r'[0-9][A-Za-z0-9._-]{0,79}', version):
                raise ValueError
        except (OSError, ET.ParseError, ValueError):
            return Check('WARN', 'Database', 'Check the embedded Derby version in the Liberty module POM.')
        artifacts = ('derby', 'derbytools', 'derbyshared')
        if all((repository / 'org/apache/derby' / name / version /
                f'{name}-{version}.jar').is_file() for name in artifacts):
            return Check('PASS', 'Database', 'Embedded Derby driver JARs are cached; datasource readiness is not verified.')
        return Check('WARN', 'Database', 'Embedded Derby driver JARs are not all cached; resolve runner dependencies before offline use.')
    if provider == 'glassfish':
        return Check('WARN', 'Database', 'GlassFish starts Derby; verify the domain JDBC resources separately. The Derby port is checked below.')
    return Check('WARN', 'Database', 'WildFly does not provision a default datasource; verify the selected standalone configuration.')


def port_check(name, port):
    # A bind probe never starts a listener or connects to an existing service.
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            if os.name == 'nt' and hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            probe.bind(('127.0.0.1', port))
    except OSError:
        return Check('FAIL', f'Port {name}', f'TCP {port} cannot be bound on IPv4 loopback; check ownership or select a free port.')
    return Check('PASS', f'Port {name}', f'TCP {port} bind succeeded on IPv4 loopback; availability may change.')


def diagnose(root, provider, repository, server_home=None, auto_provision=False, overrides=None):
    ports = dict(PORTS[provider])
    ports.update(overrides or {})
    yield from tool_checks()
    yield from artifact_checks(root, repository)
    yield server_check(root, provider, server_home, auto_provision)
    yield database_check(root, provider, repository)
    for name, port in ports.items():
        if list(ports.values()).count(port) > 1:
            yield Check('FAIL', f'Port {name}', f'TCP {port} is selected for multiple endpoints; choose distinct ports.')
        else:
            yield port_check(name, port)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('provider', choices=PORTS)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parent.parent,
                        help='runner checkout (default: this script’s checkout)')
    parser.add_argument('--local-repo', type=Path, default=Path.home() / '.m2' / 'repository',
                        help='Maven local repository (default: ~/.m2/repository)')
    parser.add_argument('--server-home', type=Path, help='selected provider distribution directory')
    parser.add_argument('--glassfish-auto-provision', action='store_true',
                        help='allow an absent managed GlassFish distribution')
    parser.add_argument('--port', action='append', default=[], metavar='NAME=NUMBER',
                        help='override a selected provider port for the bind probe only')
    args = parser.parse_args(argv)
    if args.glassfish_auto_provision and args.provider != 'glassfish':
        parser.error('auto-provision applies only to GlassFish')
    overrides = {}
    for value in args.port:
        name, sep, number = value.partition('=')
        if (not sep or name not in PORTS[args.provider] or name in overrides
                or not re.fullmatch(r'[0-9]{1,5}', number) or not 1 <= int(number) <= 65535):
            parser.error('invalid or duplicate port override for selected provider')
        overrides[name] = int(number)
    results = list(diagnose(args.root, args.provider, args.local_repo, args.server_home,
                            args.glassfish_auto_provision, overrides))
    for check in results:
        print(f'{check.status} {check.name}: {check.message}')
    return int(any(check.status == 'FAIL' for check in results))


if __name__ == '__main__':
    raise SystemExit(main())
