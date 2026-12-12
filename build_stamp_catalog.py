#!/usr/bin/env python3
"""Create the public stamp catalog; optionally stage the MELIFE Pages site.
No third-party packages required. Never rename or resize existing images.
"""
import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path

PATTERN = re.compile(r'^[A-Za-z0-9_ぁ-んァ-ヶ一-龯ー-][A-Za-z0-9_ .ぁ-んァ-ヶ一-龯ー-]{0,115}\.(?:png|gif|jpe?g|webp)$', re.I | re.ASCII)
EXTENSIONS = {'.png', '.jpg', '.jpeg', '.gif', '.webp'}


def valid(name):
    return bool(PATTERN.fullmatch(name)) and '..' not in name


def build(source, output=None):
    source = Path(source).resolve()
    stamp = source / 'stamp'
    if not (source / 'index.html').is_file():
        raise SystemExit(f'index.html not found: {source}')
    if not stamp.is_dir() or stamp.is_symlink():
        raise SystemExit(f'stamp directory not found or invalid: {stamp}')
    rows, skipped = [], []
    for p in sorted(stamp.iterdir(), key=lambda p: (p.name.casefold(), p.name)):
        if p.suffix.lower() not in EXTENSIONS:
            continue
        if not p.is_file() or p.is_symlink() or not valid(p.name) or p.stat().st_size == 0:
            skipped.append(p.name)
            print(f'WARNING: unsupported filename, empty file or nonregular image: {p.name}')
            continue
        with p.open('rb') as f:
            digest = hashlib.file_digest(f, 'sha256').hexdigest()[:16]
        if p.stat().st_size > 1024 * 1024:
            print(f'WARNING: large stamp (>1 MiB): {p.name}')
        rows.append({'name': p.name, 'revision': digest})
    dest = stamp
    if output is not None:
        output = Path(output).resolve()
        if output == source or output in source.parents or output.exists():
            raise SystemExit('Output must be a new directory outside or below the source.')
        output.mkdir(parents=True)
        # Publish only the application assets, not rules, tools, backups or other private files.
        for name in ('index.html', 'manual.html', 'CNAME', 'favicon.ico'):
            p = source / name
            if p.is_file() and not p.is_symlink():
                shutil.copy2(p, output / name)
        extra = source / "dentatsu-board"
        if extra.is_dir() and not extra.is_symlink():
            shutil.copytree(extra, output / "dentatsu-board")
        for p in source.glob("icon*.ico"):
            if p.is_file() and not p.is_symlink():
                shutil.copy2(p, output / p.name)
        dest = output / 'stamp'
        dest.mkdir()
        for row in rows:
            shutil.copy2(stamp / row['name'], dest / row['name'])
        (output / '.nojekyll').touch()
    payload = {'stamps': rows}
    if output is not None:
        payload['generatedBy'] = 'melife-stamp-catalog-v1'
    temp = dest / 'index.json.tmp'
    temp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    temp.replace(dest / 'index.json')
    print(f'{len(rows)} stamps cataloged; {len(skipped)} skipped. {dest / "index.json"}')
    return payload


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', default='.', help='Folder containing index.html and stamp/')
    parser.add_argument('--output', help='New deployment staging folder (optional)')
    args = parser.parse_args()
    build(args.source, args.output)

