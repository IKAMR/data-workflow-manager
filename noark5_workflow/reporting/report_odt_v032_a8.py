"""Optional local LibreOffice Writer export, using the same editable report."""
from pathlib import Path
from tempfile import mkdtemp
from zipfile import ZipFile
from io import BytesIO
import re
import os
import shutil
import subprocess
import time


def libreoffice_executable():
    override = os.environ.get('DWM_LIBREOFFICE')
    if override:
        p = Path(override)
        if not p.is_file():return None
        console=p.with_name('soffice.com')
        if os.name=='nt' and p.name.casefold()=='soffice.exe' and console.is_file():p=console
        return str(p.resolve())
    for name in ('soffice.com', 'soffice', 'libreoffice'):
        found = shutil.which(name)
        if found:
            p=Path(found)
            console=p.with_name('soffice.com')
            return str(console) if os.name=='nt' and p.name.casefold()=='soffice.exe' and console.is_file() else found
    for key in ('ProgramFiles', 'ProgramFiles(x86)', 'LOCALAPPDATA'):
        if os.environ.get(key):
            for name in ('soffice.com', 'soffice.exe'):
                path = Path(os.environ[key]) / 'LibreOffice' / 'program' / name
                if path.is_file():
                    return str(path)
    return None


def odt_bytes(docx, *, cancelled=None, private_parent=None):
    """Convert with a separate, temporary LibreOffice profile; no open GUI needed."""
    from .qa_complete_report_v023_a13 import _check_cancel
    exe = libreoffice_executable()
    if not exe:
        raise RuntimeError('ODT krever LibreOffice Writer lokalt. Installer LibreOffice eller fjern ODT-valget. install.bat installerer ikke LibreOffice.')
    from .report_cleanup_v032_a23 import dispose_private_tree
    root = Path(mkdtemp(prefix='dwm-odt-', dir=private_parent)).resolve()
    try:
        source = root / 'report.docx'
        source.write_bytes(docx)
        args = [exe, '-env:UserInstallation='+(root/'profile').as_uri(),
                '--headless', '--convert-to', 'odt:writer8', '--outdir', str(root), str(source)]
        _check_cancel(cancelled)
        with (root/'convert.log').open('wb') as log:
            proc = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT,
                                    creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            deadline = time.monotonic() + 300
            try:
                while proc.poll() is None:
                    _check_cancel(cancelled)
                    if time.monotonic() > deadline:
                        raise RuntimeError('ODT-konvertering overskred 5 minutter.')
                    time.sleep(.2)
            finally:
                if proc.poll() is None:
                    proc.kill()
                proc.wait()
        out = root/'report.odt'
        if proc.returncode:
            raise RuntimeError('LibreOffice kunne ikke generere ODT. Kontroller lokal Writer-installasjon.')
        # The Windows executable can be a launcher. Wait briefly for its
        # isolated Writer child to finish writing a valid archive, rather
        # than interpreting a late/locked output as successful conversion.
        from zipfile import BadZipFile
        from hashlib import sha256
        valid = None
        settle = min(deadline, time.monotonic() + 10)
        while True:
            _check_cancel(cancelled)
            try:
                data=out.read_bytes()
                with ZipFile(BytesIO(data)) as z:
                    if z.read('mimetype') != b'application/vnd.oasis.opendocument.text' or z.testzip() or 'content.xml' not in z.namelist():
                        raise BadZipFile('Ugyldig ODT')
                digest=sha256(data).digest()
                if digest==valid:
                    break
                valid=digest
            except (OSError, BadZipFile, KeyError, RuntimeError):
                valid=None
            if time.monotonic() >= settle:
                raise RuntimeError('LibreOffice leverte ikke et komplett og lesbart ODT-dokument.')
            time.sleep(.2)
        # Read from the verified immutable bytes, not a file Writer may
        # still have open. A private-profile lock can outlive the launcher.
        profile_lock=root/'profile'/'.lock'
        lock_deadline=min(deadline, time.monotonic()+3)
        try:
            while profile_lock.exists() and time.monotonic()<lock_deadline:
                _check_cancel(cancelled)
                time.sleep(.2)
        except OSError:
            pass  # a verified output remains usable; cleanup handles the lock
        _check_cancel(cancelled)
        # Writer adjusts relative links when importing DOCX into its workspace.
        # Restore only known, generated package-companion links; no private
        # conversion path should follow the document into its exported folder.
        from lxml import etree
        xlink = '{http://www.w3.org/1999/xlink}href'
        pattern = re.compile(r'(?:ks|depot|faglig)-(?:funn\.(?:csv|jsonl)|faglige-vurderinger\.html|detaljer/side-000001\.html)|evidensmanifest\.json')
        result = BytesIO()
        with ZipFile(BytesIO(data)) as zin, ZipFile(result, 'w') as zout:
            for info in zin.infolist():
                data = zin.read(info.filename)
                if info.filename == 'content.xml':
                    tree = etree.fromstring(data)
                    for link in tree.xpath('//*[local-name()="a"]'):
                        href = link.get(xlink, '')
                        match = pattern.search(href)
                        if match and match.end() == len(href):
                            link.set(xlink, match.group())
                    data = etree.tostring(tree, encoding='UTF-8', xml_declaration=True)
                zout.writestr(info, data)
        return result.getvalue()
    finally:
        # Do not let a cleanup failure mask conversion/cancel errors or
        # discard a fully validated ODT. Residuals are queued automatically.
        dispose_private_tree(root)
