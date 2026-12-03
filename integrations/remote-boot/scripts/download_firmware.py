#!/usr/bin/env python3
"""Download the two pinned official images and verify SHA-256. Never flashes hardware."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import urllib.error
import urllib.request


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    package = Path(__file__).resolve().parents[1]
    parser.add_argument('--manifest', type=Path, default=package / 'firmware_manifest.json')
    parser.add_argument('--out', type=Path, default=package / 'firmware')
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding='utf-8'))
    args.out.mkdir(parents=True, exist_ok=True)
    for item in manifest['images']:
        name = item['file']
        if Path(name).name != name:
            raise ValueError('Image filename must not contain a directory.')
        destination = args.out / name
        if destination.exists() and sha256_file(destination) == item['sha256']:
            print(f'Already verified: {name}')
            continue
        url = manifest['source'].rstrip('/') + '/' + name
        temporary = destination.with_suffix(destination.suffix + '.partial')
        print(f'Downloading: {url}')
        with urllib.request.urlopen(url, timeout=60) as response, temporary.open('wb') as stream:
            shutil.copyfileobj(response, stream, length=1024 * 1024)
        actual = sha256_file(temporary)
        if actual != item['sha256']:
            raise ValueError(f'SHA-256 mismatch for {name}: got {actual}. Do not flash the .partial file.')
        temporary.replace(destination)
        print(f'Verified: {name}')
    image = next(x['file'] for x in manifest['images'] if 'initramfs-kernel' in x['file'])
    shutil.copyfile(args.out / image, args.out / 'initramfs.bin')
    print(f'Prepared TFTP alias: {args.out / "initramfs.bin"}')
    print('No router was accessed or flashed.')
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, ValueError, KeyError, urllib.error.URLError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        raise SystemExit(1)
