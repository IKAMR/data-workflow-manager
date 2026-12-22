"""Optional local LibreOffice Writer export, using the same editable report."""
from pathlib import Path
from tempfile import TemporaryDirectory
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
        return str(p.resolve()) if p.is_file() else None
    for name in ('soffice.com', 'soffice', 'libreoffice'):
        found = shutil.which(name)
        if found:
            return found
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
    with TemporaryDirectory(prefix='dwm-odt-', dir=private_parent) as tmp:
        root = Path(tmp).resolve()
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
        if proc.returncode or not out.is_file():
            raise RuntimeError('LibreOffice kunne ikke generere ODT. Kontroller lokal Writer-installasjon.')
        with ZipFile(out) as z:
            if z.read('mimetype') != b'application/vnd.oasis.opendocument.text' or z.testzip():
                raise RuntimeError('LibreOffice leverte ikke et gyldig ODT-dokument.')
        _check_cancel(cancelled)
        # Writer adjusts relative links when importing DOCX into its workspace.
        # Restore only known, generated package-companion links; no private
        # conversion path should follow the document into its exported folder.
        from lxml import etree
        xlink = '{http://www.w3.org/1999/xlink}href'
        pattern = re.compile(r'(?:ks|depot|faglig)-(?:funn\.(?:csv|jsonl)|faglige-vurderinger\.html|detaljer/side-000001\.html)|evidensmanifest\.json')
        result = BytesIO()
        with ZipFile(out) as zin, ZipFile(result, 'w') as zout:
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
