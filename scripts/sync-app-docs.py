#!/usr/bin/env python3
"""Sync the current diagram fixture and optionally rebuild historical protocol links."""
import argparse
from pathlib import Path
import re
from urllib.parse import urlsplit, unquote

ROOT = Path(__file__).resolve().parent.parent
ALIASES = {
    'PROTOCOL.md': 'BENCHMARK-PROTOCOL.md',
    'full-pass-2026-10-18.json': 'full-pass-performance.json',
    'application-size-2026-10-18.json': 'application-size.json',
    'diagram-comparison-2026-10-18.json': 'diagram-compatibility.json',
    'diagram-compatibility.json': 'diagram-compatibility-2026-10-17.json',
    'competitor-performance-2026-10-18.json': 'performance.json',
    'mdvu-opening-optimization-2026-10-18.json': 'opening-optimization.json',
    'verification-2026-10-18.json': 'verification.json',
}
LINK = re.compile(r'(\]\()([^\s)]+)(\))')


def sync_historical_protocol(source):
    output = ROOT/'mdvu/data'
    copied = set()

    def copy(file):
        file = file.resolve(strict=True)
        if not file.is_relative_to(source):
            raise ValueError('Documentation link leaves app checkout: '+str(file))
        name = ALIASES.get(file.name, file.name)
        if file in copied:
            return name
        copied.add(file)
        if file.suffix == '.md' and 'fixtures' not in file.parts:
            def rewrite(match):
                ref = urlsplit(match[2])
                if ref.scheme or not ref.path:
                    return match[0]
                target = (file.parent/unquote(ref.path)).resolve(strict=True)
                # The historical matrix already stores its exact diagram fixture.
                if target == source/'tests/fixtures/test-diagrams.md':
                    url = 'test-diagrams.md'
                elif 'fixtures' in target.parts:
                    url = 'https://github.com/stpork/mdvu/blob/develop/'+target.relative_to(source).as_posix()
                else:
                    url = copy(target)
                return match[1]+url+('#'+ref.fragment if ref.fragment else '')+match[3]
            (output/name).write_text(LINK.sub(rewrite, file.read_text()))
        else:
            (output/name).write_bytes(file.read_bytes())
        return name

    copy(source/'test-results/benchmarks/PROTOCOL.md')
    (ROOT/'mdvu/BENCHMARK-PROTOCOL.md').write_bytes((output/'BENCHMARK-PROTOCOL.md').read_bytes())
    print(f'Synced {len(copied)} historical protocol/evidence files from {source}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='MDVu application checkout')
    parser.add_argument('--historical-protocol', action='store_true',
                        help='Also import the archived benchmark protocol from a checkout with the original evidence')
    args = parser.parse_args()
    source = args.source.resolve(strict=True)
    if args.historical_protocol:
        sync_historical_protocol(source)
    fixture = source/'tests/fixtures/test-diagrams.md'
    (ROOT/'mdvu/data/test-diagrams-current.md').write_bytes(fixture.read_bytes())
    print(f'Synced the current diagram fixture from {source}')
