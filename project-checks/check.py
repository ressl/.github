"""Update the public document index and check links using tracked files only."""
import argparse
import concurrent.futures
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import subprocess
import sys
from urllib.parse import quote, unquote, urlsplit
from urllib.request import Request, urlopen

MARKER = '\n## More documentation\n'
RAW = 'https://raw.githubusercontent.com/'
LINK = re.compile(r'\]\(([^)\s]+)\)')
PIN = re.compile(r"""(?m)^\s*(?:-\s*)?uses:\s*['"]?([\w./-]+)@([^\s'"#]+)""")


def git(*args):
    return subprocess.check_output(['git', *args]).decode('utf-8')


def tracked(path):
    return git('show', ':' + path)


def render(text, files):
    curated = text.split(MARKER, 1)[0].rstrip()
    root = re.search(r'https://raw\.githubusercontent\.com/ressl/[\w.-]+/[\w.-]+/', curated)
    if not root:
        raise ValueError('Expected raw documentation links in llms.txt')
    base = root[0]
    entries = []
    for path in sorted(files):
        p = PurePosixPath(path)
        if not (path == 'CHANGELOG.md' or
                (p.parent.as_posix() == 'docs' and p.suffix.lower() == '.md') or
                (path.startswith('recipes/') and p.name == 'README.md')):
            continue
        url = base + quote(path)
        if url + ')' in curated:
            continue
        title = re.search(r'(?m)^#\s+([^\n]+)', tracked(path))
        name = title[1].strip() if title else path
        name = name.replace('[', '').replace(']', '')
        entries.append(f'- [{name}]({url})')
    return curated + MARKER + '\n' + '\n'.join(entries) + '\n'


def link_errors(files, document, urls):
    text = tracked(document)
    text = re.sub(r'(?ms)^(\x60{3}|~{3}).*?^\1\s*$', '', text)
    for link in LINK.findall(text):
        raw = urlsplit(link)
        if raw.scheme or link.startswith('//'):
            if link.startswith(RAW) and document == 'llms.txt':
                urls.add(link)
                path = unquote(raw.path.split('/', 4)[-1])
            else:
                if raw.hostname in {'github.com', 'ressl.github.io', 'ressl.ch'}:
                    urls.add(link.split('#', 1)[0])
                continue
        elif not raw.path:
            if raw.fragment and document == 'README.md':
                names = [re.sub(r'[^\w -]', '', h.strip().lower()).replace(' ', '-')
                         for h in re.findall(r'(?m)^#+ (.+)', text)]
                if unquote(raw.fragment) not in names and f'id="{raw.fragment}"' not in text:
                    yield f'{document} has an unknown anchor {link}'
            continue
        else:
            path = posixpath.normpath(unquote(raw.path))
        if path not in files and not any(f.startswith(path.rstrip('/') + '/') for f in files):
            yield f'{document} links to a missing path {path}'


def public_link(url):
    try:
        with urlopen(Request(url, headers={'User-Agent': 'Project-documentation-check'}), timeout=16) as r:
            r.read(128)
    except OSError as exc:
        code = getattr(exc, 'code', None)
        if code in (404, 410):
            return f'Public document missing at {url}'
        print(f'Could not confirm {url} ({code or "connection error"})', file=sys.stderr)
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    change = parser.add_mutually_exclusive_group()
    change.add_argument('--write', action='store_true')
    change.add_argument('--staged', action='store_true')
    args = parser.parse_args()
    files = set(git('ls-files', '-z').split('\0')) - {''}
    if args.staged and ('llms.txt' not in files or '.github/workflows/project.yml' not in files):
        return
    current = tracked('llms.txt')
    if args.staged and MARKER not in current:
        return
    wanted = render(current, files)
    if args.staged or args.write:
        if current != wanted:
            p = Path('llms.txt')
            if p.is_symlink() or p.read_text() != current:
                sys.exit('Unstaged changes in llms.txt. Review and stage them before updating the index.')
            if args.staged and 'next-index-' in os.environ.get('GIT_INDEX_FILE', ''):
                raise SystemExit('Index refresh requires a normal staged commit. Update llms.txt with --write.')
            p.write_text(wanted)
            if args.staged:
                git('add', '--', 'llms.txt')
            print('Updated llms.txt from the staged documentation.')
        return
    errors = []
    if current != wanted:
        errors.append('Index stale. Run check.py --write against staged docs and commit llms.txt.')
    urls = set()
    for doc in ('README.md', 'AGENTS.md', 'llms.txt'):
        errors.extend(link_errors(files, doc, urls))
    for path in sorted(files):
        if path.startswith('.github/workflows/') and path.endswith(('.yaml', '.yml')):
            for name, version in PIN.findall(tracked(path)):
                if not re.fullmatch('[0-9a-f]{40}', version):
                    errors.append(f'{path} needs a full commit ID for {name}')
    if os.environ.get('CHECK_ONLINE') == 'true':
        with concurrent.futures.ThreadPoolExecutor(3) as pool:
            errors.extend(line for line in pool.map(public_link, sorted(urls)) if line)
    if errors:
        sys.exit('\n'.join(errors))
    print('Checked project links, workflow pins and the agent index.')


if __name__ == '__main__':
    main()
