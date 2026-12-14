"""Verified disposable file copies and safe viewer choices, shared by innsyn."""
from __future__ import annotations

from hashlib import new as hash_new
from pathlib import Path
import re
import stat
import tempfile

from app import portable_insight_v027_a52 as access
from app import detail_viewer_v027_a48 as detail


def copy_document(ctx, relative, algorithm, expected, *, signature=None,
                  cancelled=None, progress=None):
    """Publish only verified bytes of a supported, explicitly bound file."""
    if algorithm not in ('sha256', 'sha512') or not re.fullmatch(
            '[a-f0-9]{'+str(64 if algorithm=='sha256' else 128)+'}', expected):
        raise access.AccessError('Mangler verifiserbar dokumentattest')
    ctx.checked()
    if ctx.source is None or ctx.source_root is None:
        raise access.AccessError('Valgt Source er utilgjengelig')
    def checked_path():
        ctx.source.checked(ctx.source_root); ctx.checked()
        return access._file(ctx.source_root, relative)
    return _copy(checked_path,algorithm,expected,signature=signature,
                 temp_dir=access._check_temp_location(ctx),cancelled=cancelled,progress=progress)


def copy_artifact(root, relative, expected='', *, cancelled=None, progress=None):
    from app.context_log_v030_a18 import safe_path
    from hashlib import sha256
    root=Path(root)
    def checked_path():
        path=detail._safe_path(root,relative)[1]
        if safe_path(path) is None:
            raise access.AccessError('Utrygg eller utilgjengelig resultatsti')
        return path
    # Never treat a freshly observed digest as a prior archive attestation.
    initial=checked_path()
    signature=access._signature(initial)
    attested=bool(expected)
    if not expected:
        if signature[0]>access.MAX_COPY: raise access.AccessError('Fil overskrider kopigrensen')
        h=sha256()
        with initial.open('rb') as stream:
            for block in iter(lambda:stream.read(access.BLOCK),b''):
                access._check(cancelled); h.update(block)
        expected=h.hexdigest()
    elif not detail.HEX.fullmatch(expected):
        raise access.AccessError('Ugyldig SHA-256')
    temp=Path(tempfile.gettempdir()).resolve()
    if temp.is_relative_to(root.resolve()):
        raise access.AccessError('Midlertidig mappe ligger i valgt arkivområde')
    result=_copy(checked_path,'sha256',expected,signature=signature,temp_dir=temp,
                 cancelled=cancelled,progress=progress)
    result.attested=attested
    return result


def _copy(checked_path,algorithm,expected,*,signature=None,temp_dir=None,cancelled=None,progress=None):
    path=checked_path()
    suffix = path.suffix.lower()
    if suffix not in access.TEXT_SUFFIXES | access.BINARY_SUFFIXES:
        raise access.AccessError('Filtypen støttes ikke for sikker kopiåpning')
    before = access._signature(path)
    if signature is not None and before != signature:
        raise access.AccessError('Filens inventaridentitet er endret')
    if suffix in access.OFFICE_SUFFIXES and before[0] > 128*1024*1024:
        raise access.AccessError('Office-kopi overskrider grensen på 128 MiB')
    if before[0] > access.MAX_COPY:
        raise access.AccessError('Filen overskrider kopigrensen på 1 GiB')
    folder = tempfile.TemporaryDirectory(prefix='dwm-innsyn-', dir=temp_dir)
    target = Path(folder.name)/('dokument'+suffix)
    h = hash_new(algorithm); size = 0
    try:
        with path.open('rb') as source, target.open('xb') as out:
            first = source.read(16)
            if not access._signature_matches(suffix, first):
                raise access.AccessError('Filheader samsvarer ikke med valgt dokumenttype')
            out.write(first); h.update(first); size += len(first)
            for block in iter(lambda: source.read(access.BLOCK), b''):
                access._check(cancelled)
                size += len(block)
                if size > before[0] or size > access.MAX_COPY:
                    raise access.AccessError('Filstørrelsen endret seg under kopiering')
                h.update(block); out.write(block)
                if progress and size % (32*access.BLOCK) < access.BLOCK:
                    progress(f'Kontrollerer lokal kopi: {size:,} byte')
        access._check(cancelled)
        if (size != before[0] or h.hexdigest() != expected or
                access._signature(checked_path()) != before):
            raise access.AccessError('Dokumentets bytes samsvarer ikke med indeksert sjekksum / lagret attest')
        if suffix in access.OFFICE_SUFFIXES:
            _office_container(target,suffix)
        target.chmod(stat.S_IREAD)
        return access.DocumentCopy(folder, target, h.hexdigest(), algorithm, size, origin=path)
    except BaseException:
        folder.cleanup()
        raise


def _office_container(path,suffix):
    # Read the bounded central directory only. No extraction, macro execution,
    # external resources or Office parser in DWM.
    from zipfile import ZipFile, BadZipFile
    from pathlib import PurePosixPath
    try:
        with ZipFile(path) as archive:
            names=archive.namelist()
            folded=[n.casefold() for n in names]
            required='word/document.xml' if suffix=='.docx' else 'xl/workbook.xml'
            if (len(names)>100_000 or len(set(folded))!=len(folded)
                    or '[content_types].xml' not in folded or required not in folded
                    or any('vbaproject' in n or n.startswith('/') or '..' in PurePosixPath(n).parts
                           or '\\' in n or ':' in n for n in folded)):
                raise access.AccessError('Office-container er ukjent, har makroprosjekt eller utrygg oppføring')
    except BadZipFile as exc:
        raise access.AccessError('Office-container kan ikke leses') from exc


def viewer_command(executable, copy, protected=()):
    """No shell or executable selected from archive/evidence/cache directories."""
    program = Path(executable).resolve(strict=True)
    for root in (*protected, Path(copy).parent):
        if root and program.is_relative_to(Path(root).resolve()):
            raise ValueError('Velg et installert program utenfor arkiv- og visningsområdet')
    return detail.editor_command(str(program), copy)
