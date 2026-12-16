"""Offline checks for documentation destinations and GitHub heading fragments."""
import html
import re
import unicodedata
from urllib.parse import unquote, urlsplit


def documents(root):
    paths = [root / name for name in ('README.md', 'CONTRIBUTING.md', 'AGENTS.md')]
    for folder in ('docs', 'skills'):
        paths.extend((root / folder).rglob('*.md'))
    for manifest in (root / 'vendors').glob('*/*/*/generator.toml'):
        paths.append(manifest.parent / 'README.md')
        paths.extend(manifest.parent.glob('PROOF*.md'))
    return sorted(p for p in set(paths) if p.is_file())


def prose(text):
    """Remove fenced examples and comments, preserving source line numbers."""
    text = re.sub(r'<!--.*?-->', lambda m: '\n' * m[0].count('\n'), text, flags=re.S)
    fence = None
    lines = []
    for line in text.splitlines():
        match = re.match(r' {0,3}(`{3,}|~{3,})', line)
        if fence:
            if match and match[1][0] == fence[0] and len(match[1]) >= len(fence):
                fence = None
            lines.append('')
        elif match:
            fence = match[1]
            lines.append('')
        else:
            lines.append(line)
    return '\n'.join(lines)


def anchors(text):
    used = set()
    lines = prose(text).splitlines()
    for i, line in enumerate(lines):
        match = re.match(r' {0,3}#{1,6}\s+(.+?)(?:\s+#+)?\s*$', line)
        title = match[1] if match else None
        if title is None and i + 1 < len(lines) and line.strip() and re.fullmatch(r' {0,3}(?:=+|-+)\s*', lines[i + 1]):
            title = line.strip()
        if title is None:
            continue
        title = re.sub(r'!?\[([^]]*)\]\([^)]*\)', r'\1', title)
        title = re.sub(r'(?<!\w)(_+)(.+?)\1(?!\w)', r'\2', title)
        title = html.unescape(re.sub(r'<[^>]*>', '', title)).lower()
        title = ''.join(c for c in title if c in ' -_' or unicodedata.category(c)[0] in 'LN' or unicodedata.category(c) == 'Mn')
        base = title.replace(' ', '-')
        slug = base
        n = 0
        while slug in used:
            n += 1
            slug = f'{base}-{n}'
        used.add(slug)
    used.update(html.unescape(m[1]) for m in re.finditer(r'<[^>]+\b(?:id|name)=["\']([^"\']+)["\']', prose(text)))
    return used


DEST = r'(?:<[^>]*>|(?:[^\s()\\]|\\.|\((?:[^()\\]|\\.)*\))+)'
INLINE = re.compile(r'!?\[[^\]\n]*\]\(\s*(' + DEST + r')(?:\s+["\'][^\n]*?["\'])?\s*\)')
DEFINITION = re.compile(r'^ {0,3}\[([^]]+)\]:\s*(' + DEST + ')', re.M)


def findings(root):
    """Return diagnostics with file and line; never fetch external URLs."""
    errors = []
    cache = {}
    for path in documents(root):
        text = prose(path.read_text())
        refs = {' '.join(m[1].lower().split()): m[2] for m in DEFINITION.finditer(text)}
        # Inline code is checked separately, and cannot contain Markdown links.
        links = re.sub(r'(`+).*?\1', lambda m: ' ' * len(m[0]), text, flags=re.S)
        targets = [(m.start(), m[1]) for m in INLINE.finditer(links)]
        targets += [(m.start(), m[2]) for m in DEFINITION.finditer(links)]
        for m in re.finditer(r'!?\[([^]\n]+)\](?:\[([^]\n]*)\])?(?![(:])', INLINE.sub(lambda m: ' ' * len(m[0]), links)):
            key = ' '.join((m[2] or m[1]).lower().split())
            if key in refs:
                targets.append((m.start(), refs[key]))
            elif m[2] is not None:
                errors.append(f'{path.relative_to(root)}:{links[:m.start()].count(chr(10)) + 1}: undefined reference {key}')
        for offset, target in targets:
            target = html.unescape(re.sub(r'\\([!"#$%&\'()*+,\-./:;<=>?@\[\]^_`{|}~])', r'\1', target.strip('<>')))
            url = urlsplit(target)
            if url.scheme or url.netloc:
                continue
            dest = root / unquote(url.path).lstrip('/') if url.path.startswith('/') else path.parent / unquote(url.path)
            if not url.path:
                dest = path
            problem = None
            if not dest.exists():
                problem = 'missing destination'
            elif url.fragment:
                if dest.is_dir():
                    dest = dest / 'README.md'
                if dest.suffix.lower() == '.md' and dest.is_file():
                    if dest not in cache:
                        cache[dest] = anchors(dest.read_text())
                    if unquote(url.fragment) not in cache[dest]:
                        problem = 'missing heading'
                else:
                    problem = 'cannot resolve heading'
            if problem:
                errors.append(f'{path.relative_to(root)}:{text[:offset].count(chr(10)) + 1}: {problem}: {target}')
        for code in re.finditer(r'(`+)(.*?)\1', text, re.S):
            for m in re.finditer(r'(?<![\w/])(?:tools|tests)/[\w.-]+(?:/[\w.-]+)*', code[2]):
                if not (root / m[0]).exists():
                    errors.append(f'{path.relative_to(root)}:{text[:code.start()].count(chr(10)) + 1}: missing code path: {m[0]}')
    return errors
