"""Read-only, paged text/evidence inspection, independent of validation.

A private disposable local SQLite projection holds decoded text and structure.
Never write to the selected Source or Work artifact. Expected hashes bind the
bytes actually read; a newly calculated hash is not historical attestation.
"""
from __future__ import annotations

from contextlib import closing, contextmanager
from dataclasses import dataclass
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile

TEXT_TYPES = frozenset(('.xml', '.xsd', '.json', '.jsonl', '.ndjson', '.txt', '.log',
                        '.csv', '.tsv', '.md', '.ini', '.yaml', '.yml', '.html', '.htm'))
BLOCK = 16384
PAGE = 60
TREE_PAGE = 100
MAX_DEPTH = 256
MAX_QUERY = 240
SMALL_JSON = 8 * 1024 * 1024
HEX = re.compile(r'[a-f0-9]{64}\Z')


class DetailError(ValueError):
    pass


class IntegrityError(DetailError):
    pass


class Cancelled(DetailError):
    pass


def check(cancelled=None):
    if cancelled and cancelled():
        raise Cancelled('Innlasting avbrutt')


def linked(p):
    return p.is_symlink() or bool(getattr(p, 'is_junction', lambda: False)())


def kind_for(path):
    suffix = Path(path).suffix.lower()
    return {'.xml': 'xml', '.xsd': 'xml', '.json': 'json',
            '.jsonl': 'jsonl', '.ndjson': 'jsonl'}.get(suffix, 'text')


def supported(path):
    return bool(path) and Path(path).suffix.lower() in TEXT_TYPES


def sig(p):
    s = p.stat()
    return s.st_size, s.st_mtime_ns, s.st_dev, s.st_ino


def _safe_path(root, relative):
    root = Path(root)
    if linked(root) or not root.is_dir():
        raise DetailError('Kildemappen er utilgjengelig eller en lenke')
    root = root.resolve(strict=True)
    if not isinstance(relative, str) or '\\' in relative or ':' in relative:
        raise DetailError('Ugyldig relativ kildefil')
    path = root
    for part in relative.split('/'):
        if part in ('', '.', '..') or '\x00' in part:
            raise DetailError('Utrygg relativ kildefil')
        path = path / part
        if linked(path):
            raise DetailError('Kildereferansen inneholder en lenke')
    if not path.is_file() or not path.resolve(strict=True).is_relative_to(root):
        raise DetailError('Kildefilen finnes ikke innenfor valgt mappe')
    return root, path


@dataclass(frozen=True)
class FileRef:
    root: Path
    relative: str
    expected: str = ''
    label: str = 'Lagret fil'

    @property
    def path(self):
        return _safe_path(self.root, self.relative)[1]


def work_ref(work, relative, expected='', *, label='Work-resultat'):
    root, path = _safe_path(work, relative)
    if not supported(path):
        raise DetailError('Filtypen støttes ikke av tekstviseren')
    if expected and not HEX.fullmatch(str(expected)):
        raise DetailError('Ugyldig forventet SHA-256')
    return FileRef(root, relative, str(expected or ''), label)


def absolute_work_ref(work, file, expected='', *, label='Work-resultat'):
    """Normalize Windows 8.3 aliases, without following links inside Work."""
    root, file = Path(work), Path(file)
    if not file.is_absolute() or '..' in file.parts or linked(root):
        raise DetailError('Ugyldig absolutt kildefil')
    root = root.resolve(strict=True)
    # Resolve the Work prefix, not the selected suffix, to retain link checks.
    for parent in file.parents:
        if linked(parent):
            raise DetailError('Lenke i kildefilen')
        if parent.resolve(strict=True) == root:
            return work_ref(root, file.relative_to(parent).as_posix(), expected, label=label)
    raise DetailError('Kildefilen ligger utenfor valgt Work')


def source_ref(work, filename, expected):
    """Reuse exact configured Source resolution. Live XML requires a hash."""
    if not HEX.fullmatch(str(expected or '')) or filename not in (
            'arkivstruktur.xml', 'arkivuttrekk.xml', 'loependeJournal.xml',
            'offentligJournal.xml', 'endringslogg.xml'):
        raise DetailError('Original XML mangler entydig filnavn eller kildeattest')
    from app.ks_xml_evidence_v023_a19 import resolve_source_xml
    path = resolve_source_xml(work, filename)
    if path is None or path.name.casefold() != filename.casefold():
        raise DetailError('Original XML er ikke tilgjengelig i valgt Source')
    return work_ref(path.parent, path.name, expected, label='Original XML fra Source')


def editor_command(executable, copy):
    """A configured program file, never a command line or shell association."""
    exe = Path(executable)
    if not exe.is_absolute() or not exe.is_file():
        raise DetailError('Velg en eksisterende programfil i Setup')
    if os.name == 'nt' and exe.suffix.lower() != '.exe':
        raise DetailError('Velg en .exe-programfil, ikke .bat/.cmd eller kommandolinje')
    if os.name != 'nt' and not os.access(exe, os.X_OK):
        raise DetailError('Valgt editor er ikke kjørbar')
    return [str(exe), str(copy)]


class Reader(io.RawIOBase):
    def __init__(self, raw, cancelled):
        self.raw, self.cancelled, self.hash = raw, cancelled, sha256()

    def readable(self):
        return True

    def readinto(self, buffer):
        check(self.cancelled)
        n = self.raw.readinto(buffer)
        if n:
            self.hash.update(memoryview(buffer)[:n])
        return n


@contextmanager
def read_bytes(path, cancelled):
    with path.open('rb') as raw:
        reader = Reader(raw, cancelled)
        with io.BufferedReader(reader) as stream:
            yield stream, reader.hash


def encoding(head, kind):
    if head.startswith((b'\xff\xfe\x00\x00', b'\x00\x00\xfe\xff')):
        return 'utf-32'
    if head.startswith((b'\xff\xfe', b'\xfe\xff')):
        return 'utf-16'
    if head.startswith(b'\xef\xbb\xbf'):
        return 'utf-8-sig'
    if kind == 'xml':
        if head.startswith(b'<\x00?\x00'):
            return 'utf-16-le'
        if head.startswith(b'\x00<\x00?'):
            return 'utf-16-be'
        m = re.match(br'\s*<\?xml[^>]*\bencoding\s*=\s*[\'"]([A-Za-z0-9_.-]+)', head)
        if m:
            # Limit to well-defined text decoders (no arbitrary codec plugins).
            enc = m.group(1).decode('ascii').lower()
            if enc in ('utf-8', 'utf8', 'iso-8859-1', 'latin1', 'windows-1252', 'cp1252', 'ascii'):
                return enc
            raise DetailError('XML-tegnsett støttes ikke: ' + enc)
    return 'utf-8'


@dataclass
class Inspection:
    ref: FileRef
    folder: tempfile.TemporaryDirectory
    digest: str
    signature: tuple
    lines: int
    segments: int
    nodes: int
    structure_status: str
    encoding: str

    @property
    def db(self):
        return Path(self.folder.name) / 'inspection.sqlite'

    def close(self):
        self.folder.cleanup()

    def verify_live(self):
        if sig(self.ref.path) != self.signature:
            raise DetailError('Kildefilen er endret siden visningen ble åpnet')

    @contextmanager
    def connection(self, cancelled=None):
        check(cancelled)
        with closing(sqlite3.connect(self.db.as_uri() + '?mode=ro', uri=True)) as conn:
            conn.execute('PRAGMA query_only=ON')
            conn.set_progress_handler(lambda: 1 if cancelled and cancelled() else 0, 1000)
            conn.row_factory = sqlite3.Row
            conn.create_function('contains_fold', 3, _contains)
            yield conn

    def copy_for_editor(self, cancelled=None):
        """Copy exact verified bytes to a fresh local file, never the original."""
        self.verify_live()
        root = Path(self.folder.name)
        fd, name = tempfile.mkstemp(prefix='editor-', suffix=Path(self.ref.relative).suffix, dir=root)
        dest = Path(name)
        digest = sha256()
        try:
            with os.fdopen(fd, 'wb') as out, self.ref.path.open('rb') as inp:
                for block in iter(lambda: inp.read(1024 * 1024), b''):
                    check(cancelled)
                    digest.update(block)
                    out.write(block)
            self.verify_live()
            if digest.hexdigest() != self.digest:
                raise DetailError('SHA-256-avvik ved kopiering')
            return dest
        except BaseException:
            dest.unlink(missing_ok=True)
            raise


def _contains(previous, text, needle):
    # Include cross-segment matches, but not a match entirely in the preceding
    # segment. Casefolded tails preserve Unicode case-insensitive search.
    if not needle:
        return 0
    p = previous.casefold()
    s = p + text.casefold()
    return int(s.find(needle, max(0, len(p)-len(needle)+1)) >= 0)


def _preview(value):
    text = str(value)
    return text if len(text) <= 1500 else text[:1500] + ' … [forkortet; se originaltekst]'


class Pairs(list):
    """Preserve duplicate JSON object keys, distinct from arrays."""


class Nodes:
    def __init__(self, db, cancelled):
        self.db, self.cancelled, self.count = db, cancelled, 0

    def add(self, parent, label, kind, value='', line=0, *, exact=False):
        check(self.cancelled)
        self.count += 1
        self.db.execute('INSERT INTO nodes VALUES (?,?,?,?,?,?)',
                        (self.count, parent, label if exact else _preview(label), kind, value if exact else _preview(value), line))
        return self.count

    def xml(self, stream):
        from lxml import etree
        stack = []
        for event, element in etree.iterparse(stream, events=('start','end'),
                resolve_entities=False, load_dtd=False, no_network=True, huge_tree=False):
            check(self.cancelled)
            if event == 'start':
                if not stack and element.getroottree().docinfo.doctype:
                    raise DetailError('XML med DTD vises bare som originaltekst')
                if len(stack) >= MAX_DEPTH:
                    raise DetailError('XML-hierarkiet er for dypt')
                node = self.add(stack[-1] if stack else 0, element.tag, 'element',
                                line=int(element.sourceline or 0), exact=True)
                stack.append(node)
                for key, value in element.attrib.items():
                    self.add(node, '@'+key, 'attributt', value, int(element.sourceline or 0), exact=True)
            else:
                node = stack.pop()
                if element.text is not None:
                    self.db.execute('UPDATE nodes SET value=? WHERE id=?', (element.text, node))
                # Preserve mixed-content tail as its own node; raw text remains authoritative.
                if element.tail and element.tail.strip() and stack:
                    self.add(stack[-1], '#tail', 'tekst', element.tail, int(element.sourceline or 0))
                element.clear()
                parent = element.getparent()
                if parent is not None:
                    while element.getprevious() is not None:
                        del parent[0]
        if stack or not self.count:
            raise DetailError('Ufullstendig XML')

    def json_value(self, obj, parent=0, label='$', depth=0, line=0):
        if depth >= MAX_DEPTH:
            raise DetailError('JSON-hierarkiet er for dypt')
        if isinstance(obj, Pairs):
            node = self.add(parent, label, 'objekt', line=line)
            for key, value in obj:
                self.json_value(value, node, key, depth+1, line)
        elif isinstance(obj, list):
            node = self.add(parent, label, 'liste', line=line)
            for i, value in enumerate(obj):
                self.json_value(value, node, f'[{i}]', depth+1, line)
        else:
            self.add(parent, label, 'verdi', obj if isinstance(obj, str) else json.dumps(obj), line)

    def json_stream(self, stream):
        import ijson
        frames = []
        for event, value in ijson.basic_parse(stream):
            check(self.cancelled)
            if event == 'map_key':
                frames[-1][2] = value
                continue
            if event in ('end_map','end_array'):
                frames.pop()
                continue
            if len(frames) >= MAX_DEPTH:
                raise DetailError('JSON-hierarkiet er for dypt')
            parent = 0
            label = '$'
            if frames:
                f = frames[-1]; parent = f[0]
                if f[1] == 'liste':
                    label = f'[{f[2]}]'; f[2] += 1
                else:
                    label = f[2]
            if event in ('start_map','start_array'):
                kind = 'objekt' if event == 'start_map' else 'liste'
                node = self.add(parent, label, kind)
                frames.append([node, kind, '' if kind == 'objekt' else 0])
            else:
                self.add(parent, label, 'verdi', 'null' if value is None else
                         ('true' if value is True else 'false' if value is False else value))
        if frames or not self.count:
            raise DetailError('Ufullstendig JSON')

    def json_lines(self, stream, enc):
        text = io.TextIOWrapper(stream, encoding=enc, errors='strict', newline=None)
        try:
            line = 0
            while True:
                chunk = text.readline(SMALL_JSON+1)
                if not chunk:
                    break
                check(self.cancelled); line += 1
                if len(chunk) > SMALL_JSON:
                    raise DetailError('En JSONL-post overskrider strukturgrensen; bruk originaltekst')
                if chunk.strip():
                    self.json_value(json.loads(chunk, object_pairs_hook=Pairs, parse_constant=_bad), label=f'Linje {line}', line=line)
        finally:
            text.detach()


def _bad(value):
    raise DetailError('Ugyldig JSON-tall: ' + value)


def prepare(ref, *, cancelled=None, progress=None, structured=True, protected=()):
    """Parse all raw text; publish an ephemeral projection only after SHA checks.

    Structured parser failure leaves raw text accessible with explicit reason.
    Cancellation, decoding or SHA failure removes the entire temporary index.
    """
    path = ref.path
    signature = sig(path)
    temp=Path(tempfile.gettempdir()).resolve()
    if any(root and temp.is_relative_to(Path(root).resolve()) for root in (ref.root,*protected)):
        raise DetailError('Midlertidig mappe ligger i beskyttet arkivområde')
    folder = tempfile.TemporaryDirectory(prefix='dwm-a48-')
    db = Path(folder.name) / 'inspection.sqlite'
    kind = kind_for(path)
    try:
        with path.open('rb') as f:
            enc = encoding(f.read(512), kind)
        with closing(sqlite3.connect(db)) as conn:
            conn.executescript('''CREATE TABLE raw(id INTEGER PRIMARY KEY, line INTEGER, piece INTEGER, text TEXT, tail TEXT);
                CREATE INDEX raw_line ON raw(line,id);
                CREATE TABLE nodes(id INTEGER PRIMARY KEY,parent INTEGER,label TEXT,kind TEXT,value TEXT,line INTEGER);
                CREATE INDEX nodes_parent ON nodes(parent,id);
                CREATE INDEX nodes_label ON nodes(label,id);
                CREATE INDEX nodes_owner_system_id ON nodes(value,parent)
                WHERE kind='element' AND label='{http://www.arkivverket.no/standarder/noark5/arkivstruktur}systemID';''')
            with read_bytes(path, cancelled) as (stream, digest):
                text = io.TextIOWrapper(stream, encoding=enc, errors='strict', newline=None)
                line = 1; piece = 0; total = 0; last_line = 0; tail = ''
                try:
                    while True:
                        part = text.readline(BLOCK)
                        if not part:
                            break
                        check(cancelled)
                        end = part.endswith('\n')
                        content = part[:-1] if end else part
                        # A newline exactly at a chunk boundary terminates the
                        # existing line, not an additional empty segment.
                        if content or not piece:
                            conn.execute('INSERT INTO raw(line,piece,text,tail) VALUES (?,?,?,?)',
                                         (line,piece,content,tail))
                            total += 1; last_line = line
                        if end:
                            line += 1; piece = 0; tail = ''
                        else:
                            piece += 1; tail = (tail + content)[-MAX_QUERY:]
                        if total and total % 10000 == 0:
                            conn.commit()
                            if progress:
                                progress(f'Leser originaltekst – {last_line:,} linjer')
                finally:
                    text.detach()
                actual = digest.hexdigest()
            if (ref.expected and actual != ref.expected) or sig(ref.path) != signature:
                raise DetailError('SHA-256-avvik eller endret kildefil')
            conn.commit()
            node_count = 0
            status = 'Ingen struktur for denne filtypen'
            if structured and kind != 'text':
                if progress:
                    progress('Bygger lesbar struktur…')
                nodes = Nodes(conn, cancelled)
                try:
                    with read_bytes(path, cancelled) as (stream, digest2):
                        if kind == 'xml':
                            nodes.xml(stream)
                        elif kind == 'jsonl':
                            nodes.json_lines(stream, enc)
                        elif signature[0] <= SMALL_JSON:
                            nodes.json_value(json.loads(stream.read().decode(enc), object_pairs_hook=Pairs, parse_constant=_bad))
                        elif enc in ('utf-8','utf8'):
                            nodes.json_stream(stream)
                        else:
                            raise DetailError('Stor JSON med dette tegnsettet vises som originaltekst')
                        while stream.read(1024*1024):
                            check(cancelled)
                        if digest2.hexdigest() != actual or sig(ref.path) != signature:
                            raise IntegrityError('Kildefilen er endret under strukturlesing')
                    node_count = nodes.count
                    status = 'Lesestruktur for elementer/verdier; originaltekst er autoritativ (lange verdier forkortes i treet)'
                    conn.commit()
                except (Cancelled, IntegrityError):
                    raise
                except Exception as exc:
                    # A malformed document is still inspectable as original text.
                    # Do not expose any partial structure as a complete tree.
                    conn.rollback()
                    status = 'Struktur utilgjengelig: ' + str(exc)
                    if sig(ref.path) != signature:
                        raise DetailError('Kildefilen er endret under innlasting') from exc
            check(cancelled)
            if sig(ref.path) != signature:
                raise DetailError('Kildefilen er endret under innlasting')
            return Inspection(ref, folder, actual, signature, last_line, total, node_count, status, enc)
    except BaseException:
        folder.cleanup()
        raise


def raw_page(index, segment=1, *, cancelled=None):
    segment = max(1, min(int(segment), max(1,index.segments)))
    start = (segment-1)//PAGE*PAGE+1
    with index.connection(cancelled) as c:
        rows = [dict(r) for r in c.execute('SELECT id,line,piece,text FROM raw WHERE id>=? ORDER BY id LIMIT ?', (start,PAGE))]
    return dict(rows=rows, start=start, total=index.segments, lines=index.lines, selected=segment)


def line_segment(index, line, *, cancelled=None):
    if not 1 <= int(line) <= index.lines:
        raise DetailError('Linjen finnes ikke i den verifiserte filen')
    with index.connection(cancelled) as c:
        return c.execute('SELECT id FROM raw WHERE line=? ORDER BY id LIMIT 1',(int(line),)).fetchone()[0]


def search(index, needle, position=0, *, cancelled=None):
    needle = str(needle).casefold()
    if not needle or len(needle)>MAX_QUERY:
        raise DetailError(f'Søk må ha 1–{MAX_QUERY} tegn')
    with index.connection(cancelled) as c:
        where = 'contains_fold(tail,text,?)'
        total = c.execute('SELECT count(*) FROM raw WHERE '+where,(needle,)).fetchone()[0]
        if not total:
            return dict(total=0, position=0, segment=None)
        position = max(0,min(int(position),total-1))
        segment = c.execute('SELECT id FROM raw WHERE '+where+' ORDER BY id LIMIT 1 OFFSET ?',(needle,position)).fetchone()[0]
    return dict(total=total,position=position,segment=segment)


def tree_page(index, parent=0, page=0, *, cancelled=None):
    with index.connection(cancelled) as c:
        total = c.execute('SELECT count(*) FROM nodes WHERE parent=?',(parent,)).fetchone()[0]
        page = max(0,min(int(page),max(0,(total-1)//TREE_PAGE)))
        rows = [dict(r) for r in c.execute('''SELECT n.id,n.parent,n.label,n.kind,substr(n.value,1,8000) AS value,n.line,(SELECT count(*) FROM nodes x WHERE x.parent=n.id) children
            FROM nodes n WHERE parent=? ORDER BY id LIMIT ? OFFSET ?''',(parent,TREE_PAGE,page*TREE_PAGE))]
        trail = []
        while parent:
            r = c.execute('SELECT id,parent,label FROM nodes WHERE id=?',(parent,)).fetchone()
            if r is None or len(trail)>MAX_DEPTH:
                raise DetailError('Ugyldig strukturell navigasjon')
            trail.append(dict(r)); parent = r['parent']
    return dict(rows=rows,total=total,page=page,trail=list(reversed(trail)))
