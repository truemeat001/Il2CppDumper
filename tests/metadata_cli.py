"""Black-box synthetic metadata CLI regression tests.

Pass the built CLI command, e.g. python3 tests/metadata_cli.py dotnet /build/Il2CppDumper.dll.
Does not use game files or claim that a supported header validates a whole metadata table.
"""
from pathlib import Path
from struct import pack
from subprocess import run
from sys import argv
from tempfile import TemporaryDirectory


def check(command, args, status, expected):
    result = run(command + [str(a) for a in args], capture_output=True, encoding="utf-8", errors="replace", timeout=10)
    output = result.stdout + result.stderr
    assert result.returncode == status, (args, status, result.returncode, output)
    assert expected in output, (args, expected, output)
    return output


def main():
    command = argv[1:]
    if not command:
        raise SystemExit(__doc__)
    with TemporaryDirectory() as temp:
        root = Path(temp)
        fake_binary = root / 'fake-native.bin'
        standard = root / 'standard.dat'
        htpx = root / 'opaque.dat'
        truncated = root / 'truncated.dat'
        unknown = root / 'unrecognized.dat'
        unsupported = root / 'unsupported.dat'
        fake_binary.write_bytes(b'\x7fELF\x02')
        standard.write_bytes(pack('<II', 0xFAB11BAF, 31))
        htpx.write_bytes(b'HTPX\x00\x01\x02\x03')
        truncated.write_bytes(pack('<I', 0xFAB11BAF) + b'\x1f')
        unknown.write_bytes(b'TEST\x00\x01\x02\x03')
        unsupported.write_bytes(pack('<II', 0xFAB11BAF, 99))
        fixtures = [fake_binary, standard, htpx, truncated, unknown, unsupported]
        original = {f: f.read_bytes() for f in fixtures}

        check(command, ['--help'], 0, '--metadata-info')
        check(command, ['--metadata-info', standard], 0, 'version 31. Header only')
        check(command, ['--metadata-info', htpx], 2, 'No conversion was performed')
        check(command, ['--metadata-info', truncated], 2, 'header not found or truncated')
        check(command, ['--metadata-info', unknown], 2, 'header not found or truncated')
        check(command, ['--metadata-info', unsupported], 2, 'version 99')
        check(command, ['--metadata-info'], 2, 'usage:')
        check(command, [fake_binary, htpx, root], 2, 'HTPX container')
        check(command, [htpx, fake_binary, root], 2, 'HTPX container')
        check(command, ['--metadata', htpx, fake_binary, root], 2, 'HTPX container')
        check(command, ['--metadata', unknown, fake_binary, root], 2, 'header not found or truncated')
        # An 8-byte standard fixture is allowed past the header gate, but must fail table parsing.
        # CLI should not prompt after an error when invoked with arguments.
        check(command, ['--metadata', standard, fake_binary, root], 1, 'Initializing metadata')
        assert {f: f.read_bytes() for f in fixtures} == original
        assert set(root.iterdir()) == set(fixtures), list(root.iterdir())
    print('12 CLI checks passed; fixtures unchanged; no dump output was produced.')


if __name__ == '__main__':
    main()
