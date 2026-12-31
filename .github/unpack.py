# SPDX-License-Identifier: Apache-2.0
"""Unpack one uploaded zip into Submission.lean and Submission/, commit the files, and write the result at the top of README.md.

The zip is data from its author: nothing in it is run or imported. A zip with a link, a path outside its folder, a password
or a file above a limit is refused as a whole. The limits are those of the verifier (scripts/verifier.py in
bigospeedrun/verifier), with a limit on the number of files and on the zip itself."""
import json
import lzma
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from urllib.parse import urlencode
import zipfile
import zlib

MAX_ZIP = 50_000_000
MAX_ENTRIES = 10_000
MAX_LEAN = 20_000_000
MAX_DATA = 1_000_000
MAX_MANIFEST = 1_000
MAX_TOTAL = 150_000_000
SIZES = {MAX_ZIP: '50 MB', MAX_LEAN: '20 MB', MAX_DATA: '1 MB', MAX_MANIFEST: '1 KB', MAX_TOTAL: '150 MB'}
FORM = 'https://github.com/bigospeedrun/verifier/issues/new'
START, END = '<!-- result start -->', '<!-- result end -->'
MODULE_PART = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')
DATA_PART = re.compile(r'[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}')
CREDIT = ('LICENSE', 'NOTICE', 'AUTHORS', 'CREDITS', 'COPYING')
README = ('README', 'README.MD', 'README.TXT')


class Refused(Exception):
    pass


def shown(name):
    """A name from the zip, safe to show in Markdown and in the log."""
    text = re.sub(r'[^A-Za-z0-9_./ -]', '?', name)
    return '`' + (text if len(text) <= 80 else text[:77] + '...') + '`'


def check_entry(entry):
    """The path of a normal file as parts, or None for a folder. One unsafe entry refuses the whole zip."""
    name = entry.filename
    kind = stat.S_IFMT(entry.external_attr >> 16)
    if kind not in (0, stat.S_IFREG, stat.S_IFDIR):
        raise Refused(f'{shown(name)} is a link or a special file. Only normal files are allowed.')
    parts = name.rstrip('/').split('/')
    if ('\\' in name or '\0' in entry.orig_filename or re.match(r'[A-Za-z]:', name)
            or any(part in ('', '.', '..') for part in parts)):
        raise Refused(f'{shown(name)} is a path outside the folder of the zip, or not a normal path.')
    if entry.flag_bits & 1:
        raise Refused('it has a password. Make it without a password.')
    return None if entry.is_dir() or kind == stat.S_IFDIR else tuple(parts)


def place(rel):
    """(target path, size limit) of a file, by its path next to Submission.lean, or None for a file that is left out."""
    if rel == ('Submission.lean',) or rel[:1] == ('Submission',) and rel[-1].endswith('.lean'):
        if not all(MODULE_PART.fullmatch(part) for part in (*rel[:-1], rel[-1].removesuffix('.lean'))):
            raise Refused(f"the name {shown('/'.join(rel))} does not work as a Lean module. Use only letters, digits and _, "
                          'and no digit at the start of a name.')
        return '/'.join(rel), MAX_LEAN
    if len(rel) > 1 and rel[0] == 'Submission' and rel[-1].endswith('.json') and all(map(DATA_PART.fullmatch, rel)):
        return '/'.join(rel), MAX_DATA
    if len(rel) != 1 or not DATA_PART.fullmatch(rel[0]):
        return None
    if rel[0] == 'manifest.json':
        return rel[0], MAX_MANIFEST
    if rel[0].upper() in README:
        return 'README-proof.md', MAX_DATA
    if rel[0].upper().startswith(CREDIT):
        return rel[0], MAX_DATA
    return None


def plan(entries):
    """{target path: (zip entry, size limit)} and the number of files that are left out."""
    files = {}
    for entry in entries:
        parts = check_entry(entry)
        if parts is None or parts[0] == '__MACOSX':
            continue
        if parts in files:
            raise Refused(f"{shown('/'.join(parts))} is in it twice.")
        files[parts] = entry
    roots = sorted((parts[:-1] for parts in files if parts[-1] == 'Submission.lean'), key=len)
    if not roots:
        near = next((parts for parts in files if parts[-1].lower() == 'submission.lean'), None)
        raise Refused('it has no file `Submission.lean`.' + (
            f" It has {shown('/'.join(near))}: write the name with a capital S." if near else ''))
    root = roots[0]
    if len(roots) > 1 and len(roots[1]) == len(root):
        raise Refused('it has more than one `Submission.lean`. Make one zip for each result.')
    wanted, lower, left_out = {}, set(), 0
    for parts, entry in files.items():
        placed = place(parts[len(root):]) if parts[:len(root)] == root else None
        if placed is None:
            left_out += 1
            continue
        target, limit = placed
        if entry.file_size > limit:
            raise Refused(f"{shown('/'.join(parts))} is larger than {SIZES[limit]}.")
        if target.lower() in lower:
            raise Refused(f"{shown('/'.join(parts))} is in it twice, with a different use of capital letters.")
        lower.add(target.lower())
        wanted[target] = placed[1], entry
    return wanted, left_out


def unpack(path, folder):
    """Write the wanted files of the zip into an empty folder. The sizes are counted while reading, not taken from the zip."""
    if path.is_symlink() or not path.is_file():
        raise Refused('it is not a normal file.')
    if path.stat().st_size > MAX_ZIP:
        raise Refused(f'it is larger than {SIZES[MAX_ZIP]}.')
    try:
        with zipfile.ZipFile(path) as archive:
            entries = archive.infolist()
            if len(entries) > MAX_ENTRIES:
                raise Refused(f'it has more than {MAX_ENTRIES} files.')
            wanted, left_out = plan(entries)
            total = 0
            for target, (limit, entry) in wanted.items():
                out = folder / PurePosixPath(target)
                out.parent.mkdir(parents=True, exist_ok=True)
                size = 0
                with archive.open(entry) as source, open(out, 'xb') as sink:
                    while chunk := source.read(1 << 16):
                        size += len(chunk)
                        total += len(chunk)
                        if size > limit:
                            raise Refused(f'{shown(target)} is larger than {SIZES[limit]}.')
                        if total > MAX_TOTAL:
                            raise Refused(f'its files are larger than {SIZES[MAX_TOTAL]} in total.')
                        sink.write(chunk)
    except (zipfile.BadZipFile, zlib.error, lzma.LZMAError, EOFError, NotImplementedError, RuntimeError, OSError, ValueError):
        raise Refused('it is damaged or not a normal zip. Make the zip again.') from None
    return list(wanted), left_out


def manifest(folder):
    """The problem and the bound of an optional manifest.json, only to fill in the form."""
    try:
        data = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
        values = {'problem': data.get('problem'), 'bound': data.get('bound')}
    except (OSError, ValueError, AttributeError, RecursionError):
        return {}
    shapes = {'problem': r'[a-z0-9-]{1,40}', 'bound': r'[ -~]{1,200}'}
    return {key: value for key, value in values.items() if isinstance(value, str) and re.fullmatch(shapes[key], value)}


def git(*args):
    return subprocess.run(['git', *args], check=True, stdout=subprocess.PIPE, text=True).stdout


def commit(message):
    git('-c', 'user.name=github-actions[bot]', '-c', 'user.email=41898282+github-actions[bot]@users.noreply.github.com',
        'commit', '-q', '-m', message)
    return git('rev-parse', 'HEAD').strip()


def replace_files(folder, files):
    """Remove the files of the last upload and add the new ones."""
    old = git('ls-files', '-z', '--', 'Submission.lean', 'Submission', 'README-proof.md', 'manifest.json',
              *(f':(top,icase,glob){name}*' for name in CREDIT)).split('\0')
    if any(old):
        git('rm', '-q', '--', *filter(None, old))
    for name in files:
        target = Path(name)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(folder / name, target)
    git('add', '-f', '--', *files)


def write_result(text):
    """Put the result between the two markers of README.md, or at its top when the author changed the file."""
    readme = Path('README.md')
    old = ''
    if readme.is_symlink():
        readme.unlink()
    elif readme.is_file():
        old = readme.read_text(encoding='utf-8', errors='replace')
    before, start, rest = old.partition(START)
    _, end, after = rest.partition(END)
    if not start or not end:
        before, after = '', '\n\n' + old
    readme.write_text(f'{before}{START}\n{text}\n{END}{after}', encoding='utf-8')
    git('add', '--', 'README.md')


def main():
    zips = sorted(path.name for path in Path('.').iterdir() if path.name.lower().endswith('.zip'))
    if not zips:
        print('There is no zip in the first folder of the repository: nothing to do.')
        return 0
    reason = None
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary) / 'files'
        folder.mkdir()
        try:
            if len(zips) > 1:
                raise Refused('there is more than one zip. Upload one zip, and wait for its result before the next one.')
            files, left_out = unpack(Path(zips[0]), folder)
        except Refused as error:
            reason = str(error)
        git('rm', '-q', '--', *zips)
        if reason is None:
            replace_files(folder, files)
            fill = manifest(folder)
            sha = commit(f'Unpack the zip: {len(files)} files')
    if reason is not None:
        print('The zip was not accepted: ' + reason)
        write_result(f'> [!CAUTION]\n> **The zip was not accepted:** {reason}\n>\n'
                     '> The files of your last upload did not change. Correct the zip and upload it again.')
        commit('The zip was not accepted')
    else:
        print('The zip is unpacked. The result is at the top of README.md.')
        count = f'Lean files: {sum(name.endswith(".lean") for name in files)}.'
        if left_out:
            count += f' Other files that were left out: {left_out}.'
        if os.environ['PRIVATE'] == 'true':
            write_result('> [!WARNING]\n> **Your files are unpacked, but this repository is private,** so the verifier cannot read it. '
                         f'Make it public in Settings, and upload the zip again.\n>\n> {count}')
        else:
            # GitHub fills in text fields from the link, but not the list of problems. So the result names the problem.
            query = {'template': 'lean-submission.yml', 'repository': os.environ['REPOSITORY_URL'], 'commit': sha}
            if 'bound' in fill:
                query['bound'] = fill['bound']
            if len(fill) == 2:
                query['title'] = f"[Lean submission] {fill['problem']} {fill['bound']}"
            problem = f"the problem `{fill['problem']}`" if 'problem' in fill else 'your problem'
            write_result(f'> [!TIP]\n> **Your proof is ready to send.** [Open the form]({FORM}?{urlencode(query)}). In the form, choose {problem}, '
                         f'{"check" if "bound" in fill else "write"} the bound, and press **Create**.\n>\n> {count} Commit: `{sha}`')
        commit('Write the link to the form')
    git('push', '-q', 'origin', 'HEAD:refs/heads/' + os.environ['BRANCH'])
    return 0 if reason is None else 1


if __name__ == '__main__':
    sys.exit(main())
