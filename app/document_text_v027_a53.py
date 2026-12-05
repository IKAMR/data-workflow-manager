"""Bounded, local document-text extraction worker for internal DWM insight.

Called on a temporary copy by a supervised subprocess. Never executes document
content, loads external relationships, performs OCR or accesses a remote service.
Text extraction is a convenience projection, not a format/Noark validation.
"""
from __future__ import annotations

import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

MAX_FILE_BYTES = 128 * 1024 * 1024
MAX_TEXT = 2_000_000
MAX_PDF_PAGES = 2000
MAX_XML_BYTES = 48 * 1024 * 1024
MAX_ZIP_MEMBERS = 10_000
MAX_RESULT_BYTES = 14 * 1024 * 1024
TIMEOUT_SECONDS = 45
MAX_WORKER_RSS = 768 * 1024 * 1024
TEXT_SUFFIXES = frozenset(('.txt', '.csv', '.tsv', '.log', '.xml', '.json', '.md'))
SUPPORTED = TEXT_SUFFIXES | {'.pdf', '.docx'}
WORD_NS = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'


class TextLimit:
    def __init__(self):
        self.chunks = []
        self.length = 0
        self.limited = False

    def add(self, value):
        if not value:
            return
        value = str(value).replace('\x00', '')
        available = MAX_TEXT - self.length
        if len(value) > available:
            self.limited = True
        if available > 0:
            self.chunks.append(value[:available]); self.length += min(len(value), available)

    def result(self):
        text = ''.join(self.chunks)
        if not text.strip():
            return 'empty', '', ('Ingen tekst i avgrenset behandlet del av dokumentet' if self.limited else 'Ingen ekstraherbar tekst (eventuelt skannet dokument uten tekstlag)')
        return ('limited' if self.limited else 'indexed', text,
                'Tekst avgrenset av pilotens tekst-/sidegrense' if self.limited else 'Tekst ekstrahert')


def _plain(path, out):
    raw = path.read_bytes()
    if len(raw) > MAX_FILE_BYTES:
        raise ValueError('Fil overskrider pilotens størrelsesgrense')
    if raw.startswith((b'\xff\xfe', b'\xfe\xff')):
        text = raw.decode('utf-16', errors='strict')
    else:
        if b'\x00' in raw:
            raise ValueError('Binær fil med tekstfilendelse')
        try:
            text = raw.decode('utf-8-sig', errors='strict')
        except UnicodeDecodeError:
            text = raw.decode('cp1252', errors='strict')
    if text and sum(ord(c) < 32 and c not in '\r\n\t\f' for c in text[:65536]) > len(text[:65536]) * .01:
        raise ValueError('Tekstfil inneholder uventede kontrolltegn')
    out.add(text)


def _pdf(path, out):
    from pypdf import PdfReader
    with path.open('rb') as stream:
        if not stream.read(1024).lstrip().startswith(b'%PDF-'):
            raise ValueError('PDF-header mangler')
        stream.seek(0)
        reader = PdfReader(stream, strict=False)
        if reader.is_encrypted:
            return 'protected', '', 'Kryptert PDF; ingen passordforsøk'
        count = len(reader.pages)
        for n in range(min(count, MAX_PDF_PAGES)):
            text = reader.pages[n].extract_text() or ''
            out.add(text); out.add('\n')
            if out.limited:
                break
        if count > MAX_PDF_PAGES:
            out.limited = True
    return out.result()


def _docx(path, out):
    from lxml import etree
    # Read only explicit textual OOXML parts; no ZIP extraction, macros,
    # embedded objects, external links or relationship traversal.
    allowed = re.compile(r'word/(?:document|footnotes|endnotes|header[0-9]+|footer[0-9]+)\.xml\Z')
    with ZipFile(path) as z:
        entries = z.infolist()
        if len(entries) > MAX_ZIP_MEMBERS:
            raise ValueError('For mange ZIP-medlemmer')
        selected = [i for i in entries if allowed.fullmatch(i.filename)]
        names = [i.filename for i in selected]
        if 'word/document.xml' not in names or len(set(names)) != len(names):
            raise ValueError('Ugyldige eller dupliserte DOCX-tekstdeler')
        if sum(i.file_size for i in selected) > MAX_XML_BYTES:
            raise ValueError('DOCX-tekstdeler overskrider ukomprimert grense')
        for info in sorted(selected, key=lambda i: (i.filename != 'word/document.xml', i.filename)):
            with z.open(info) as stream:
                data = stream.read(MAX_XML_BYTES + 1)
            if len(data) != info.file_size or len(data) > MAX_XML_BYTES:
                raise ValueError('Ugyldig DOCX-størrelse')
            parser = etree.XMLParser(resolve_entities=False, load_dtd=False, no_network=True, huge_tree=False)
            root = etree.fromstring(data, parser)
            if root.getroottree().docinfo.doctype:
                raise ValueError('DTD i DOCX-tekstdel')
            # Runs in a paragraph concatenate, so a word split between runs
            # remains searchable. Paragraphs, tabs and breaks stay separated.
            for paragraph in root.iter(WORD_NS + 'p'):
                for element in paragraph.iter():
                    if element.tag == WORD_NS + 't':
                        out.add(element.text)
                    elif element.tag in (WORD_NS + 'tab', WORD_NS + 'br', WORD_NS + 'cr'):
                        out.add(' ')
                out.add('\n')
                if out.limited:
                    return


def extract(path):
    """Return status, extracted text, explanation. Exceptions become per-file errors."""
    path = Path(path)
    suffix = path.suffix.casefold()
    if suffix not in SUPPORTED:
        return 'unsupported', '', 'Filtype ikke støttet av denne tekstindeksen'
    if path.stat().st_size > MAX_FILE_BYTES:
        return 'too_large', '', 'Fil overskrider valgt filstørrelsesgrense'
    out = TextLimit()
    if suffix == '.pdf':
        return _pdf(path, out)
    if suffix == '.docx':
        _docx(path, out)
    else:
        _plain(path, out)
    return out.result()


def _worker_policy(raw):
    global MAX_FILE_BYTES, MAX_TEXT, MAX_PDF_PAGES, MAX_XML_BYTES
    policy = json.loads(raw)
    bounds = {'file_bytes': (1024*1024,128*1024*1024), 'text_chars': (1000,2_000_000),
              'pdf_pages': (1,2000), 'xml_bytes': (1024*1024,48*1024*1024),
              'timeout': (1,600), 'worker_rss': (128*1024*1024,768*1024*1024),
              'entries': (100,500_000), 'depth': (1,64), 'reserve': (64*1024*1024,16384*1024*1024)}
    if not isinstance(policy,dict) or set(policy)!=set(bounds) or any(
            type(policy[k]) is not int or not low<=policy[k]<=high for k,(low,high) in bounds.items()):
        raise ValueError('Ugyldig tekstprosess-policy')
    MAX_FILE_BYTES=policy['file_bytes']; MAX_TEXT=policy['text_chars']
    MAX_PDF_PAGES=policy['pdf_pages']; MAX_XML_BYTES=policy['xml_bytes']


def main():
    # Only parent-generated copy/output names are supplied by the supervisor.
    if len(sys.argv) not in (3,4):
        return 2
    try:
        if len(sys.argv)==4:
            _worker_policy(sys.argv[3])
        try:
            status, text, detail = extract(Path(sys.argv[1]))
        except Exception as exc:
            status, text, detail = 'error', '', f'{type(exc).__name__}: {exc}'[:1200]
        raw = json.dumps({'status': status, 'text': text, 'detail': detail}, ensure_ascii=False).encode('utf-8')
        if len(raw) > MAX_RESULT_BYTES:
            raise ValueError('Ekstrahert resultat overskrider grense')
        with Path(sys.argv[2]).open('xb') as handle:
            handle.write(raw)
        return 0
    except Exception:
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
