"""Explicit physical workspace and restartable, byte-verified file transfer.

A local plan is immutable; a transfer creates its own uniquely named target
with payload and separate evidence. No transfer overwrites a published file.
"""
from __future__ import annotations

from contextlib import closing, contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import shutil
import sqlite3
import stat
import subprocess
import time
from types import SimpleNamespace
import uuid

ROLES = {
    'working_copy':'Arbeidskopi',
    'backup':'Sikkerhetskopi',
    'quarantine':'Karantene',
    'preservation_candidate':'Kandidat til bevaringskopi (ikke godkjent)',
}
OPERATION_ID='physical_verified_transfer'
BLOCK=1024*1024
RESERVE=64*1024*1024
ROBOCOPY_THRESHOLD=64*1024*1024


def utc():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def check_cancel(cancelled):
    if cancelled():raise InterruptedError('Avbrutt av bruker')


def is_link(st):
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st,'st_file_attributes',0)&0x400)


def identity(st):
    if not st.st_ino:raise ValueError('Filsystemet gir ingen entydig mappeidentitet')
    return [str(st.st_dev),str(st.st_ino)]


def signature(st):
    return [str(st.st_dev),str(st.st_ino),st.st_size,st.st_mtime_ns]


def directory(path):
    """Check existing path components before resolving (junctions included)."""
    path=Path(os.path.abspath(os.fspath(path)))
    for part in (path,*path.parents):
        st=part.lstat()
        if is_link(st) or not stat.S_ISDIR(st.st_mode):
            raise ValueError('Utrygg mappe eller lenke: '+str(part))
    return path.resolve(strict=True)


def same(a,b):
    try:return os.path.samefile(a,b)
    except OSError:return False


def under(path,root):
    a,b=Path(path).resolve(),Path(root).resolve()
    if a.is_relative_to(b):return True
    # Drive letters, UNC vs mapped shares, and aliases may identify one object.
    return any(same(p,b) for p in (a,*a.parents))


def disjoint(a,b):
    return not under(a,b) and not under(b,a)


def safe_rel(value):
    p=PurePosixPath(value);w=PureWindowsPath(value)
    if (not value or p.is_absolute() or w.drive or w.root or '..' in p.parts
            or chr(92) in value or ':' in value or p.as_posix()!=value or value=='.'):
        raise ValueError('Utrygg manifeststi: '+str(value))
    return Path(*p.parts)


def existing_file(path):
    st=path.lstat()
    if is_link(st) or not stat.S_ISREG(st.st_mode) or st.st_nlink>1:
        # No hardlink targets in publish tree or private staging.
        raise ValueError('Utrygg fil (lenke/ikke ordinær): '+str(path))
    return st


def digest(path,cancelled=lambda:False,*,source=False):
    before=path.lstat() if source else existing_file(path)
    if is_link(before) or not stat.S_ISREG(before.st_mode):
        raise ValueError('Utrygg kildefil: '+str(path))
    h=hashlib.sha256()
    with path.open('rb') as f:
        if signature(os.fstat(f.fileno()))!=signature(before):
            raise ValueError('Fil ble byttet før lesing: '+str(path))
        while chunk:=f.read(BLOCK):
            check_cancel(cancelled);h.update(chunk)
        if signature(os.fstat(f.fileno()))!=signature(before):
            raise ValueError('Fil endret under lesing: '+str(path))
    if signature(path.lstat())!=signature(before):
        raise ValueError('Fil endret etter lesing: '+str(path))
    return h.hexdigest(),before


def write_json(path,value):
    with Path(path).open('x',encoding='utf-8',newline='\n') as f:
        json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())


def append_json(path,value):
    with Path(path).open('a',encoding='utf-8',newline='\n') as f:
        f.write(json.dumps(value,ensure_ascii=False,separators=(',',':'))+'\n');f.flush();os.fsync(f.fileno())


def exclusive_copy(source,target):
    # Evidence is small or streaming. Neither existing destination nor links
    # may be opened for writing.
    with Path(source).open('rb') as src,Path(target).open('xb') as dst:
        shutil.copyfileobj(src,dst,BLOCK);dst.flush();os.fsync(dst.fileno())


def connect(path):
    db=sqlite3.connect(path,timeout=1)
    db.row_factory=sqlite3.Row
    return db


def select_entries(source,selection=None,cancelled=lambda:False):
    source=Path(source)
    if selection is None:
        with os.scandir(source) as entries:
            roots=[entry.name for entry in entries]
    else:
        roots=list(dict.fromkeys(selection))
        if not roots:raise ValueError('Velg minst én fil eller mappe')
        for rel in roots:
            if len(safe_rel(rel).parts)!=1:raise ValueError('Utvalg må være direkte barn av kildemappen')
    if not roots and selection is not None:raise ValueError('Tomt utvalg')
    device=source.stat().st_dev
    stack=[source/safe_rel(x) for x in reversed(sorted(roots))]
    seen=set()
    while stack:
        check_cancel(cancelled);path=stack.pop()
        rel=path.relative_to(source).as_posix()
        # Case-insensitive target collisions must never overwrite; reject even
        # on case-sensitive machines for portable manifests.
        key=rel.casefold()
        if key in seen:raise ValueError('Kollisjon i relative stier: '+rel)
        seen.add(key)
        st=path.lstat()
        if is_link(st) or st.st_dev!=device:
            raise ValueError('Lenke/reparse-punkt eller annet volum i utvalg: '+rel)
        if stat.S_ISDIR(st.st_mode):
            yield rel,'dir',st
            with os.scandir(path) as entries:
                children=sorted((Path(e.path) for e in entries),key=lambda p:p.name,reverse=True)
            stack.extend(children)
        elif stat.S_ISREG(st.st_mode):
            yield rel,'file',st
        else:raise ValueError('Ikke ordinær fil eller mappe: '+rel)


class WorkspaceCatalog:
    """Physical workspace metadata, not a mutation of the authoritative Job."""
    def __init__(self,base):
        self.base=directory(base)
        self.path=self.base/'physical-workspaces.sqlite'
        if self.path.exists() or self.path.is_symlink():existing_file(self.path)
        with closing(connect(self.path)) as db,db:
            db.execute('''CREATE TABLE IF NOT EXISTS areas(
                id TEXT PRIMARY KEY,path TEXT NOT NULL,device TEXT,inode TEXT,
                role TEXT NOT NULL,profile TEXT NOT NULL,label TEXT NOT NULL,registered TEXT NOT NULL,
                UNIQUE(path,role))''')

    def register(self,path,role,profile,label,*,protected=()):
        path=directory(path)
        if role not in ROLES:raise ValueError('Ukjent arbeidsområderolle')
        if any(not disjoint(path,p) for p in protected):
            raise ValueError('Arbeidsområdet overlapper Source, Work eller arkivområde')
        if not disjoint(path,self.base):
            raise ValueError('Arbeidsområdet overlapper DWM-registeret')
        st=path.stat();identity(st)
        with closing(connect(self.path)) as db,db:
            old=db.execute('SELECT * FROM areas WHERE path=? AND role=?',(str(path),role)).fetchone()
            if old:
                if [old['device'],old['inode']]!=identity(st) or old['profile']!=profile:
                    raise ValueError('Eksisterende registrering har annen identitet eller profil')
                return old['id']
            uid=str(uuid.uuid4())
            db.execute('INSERT INTO areas VALUES(?,?,?,?,?,?,?,?)',
                       (uid,str(path),str(st.st_dev),str(st.st_ino),role,str(profile),str(label),utc()))
            return uid

    def rows(self):
        with closing(connect(self.path)) as db:
            rows=[dict(r) for r in db.execute('SELECT * FROM areas ORDER BY registered DESC')]
        # Don't probe offline/network roots on UI thread. Registered is a
        # reference, not an assertion of availability or verified contents.
        return rows

    def resolve(self,uid):
        row=next((r for r in self.rows() if r['id']==uid),None)
        if not row:raise ValueError('Ukjent arbeidsområde')
        path=directory(row['path'])
        if identity(path.stat())!=[row['device'],row['inode']]:
            raise ValueError('Registrert arbeidsområde har endret identitet')
        return path,row


def plans(base):
    """Read local immutable plans only; no probes against Source/destination."""
    result=[]
    for p in Path(base).glob('transfer-*'):
        try:
            if p.is_symlink() or not p.is_dir():continue
            item=load_plan(p)
            result.append(item)
        except (OSError,ValueError,KeyError,TypeError):continue
    return sorted(result,key=lambda x:x['created'],reverse=True)


def load_plan(folder):
    folder=directory(folder)
    path=folder/'plan.json';existing_file(path)
    p=json.loads(path.read_text(encoding='utf-8'))
    if p.get('schema')!='dwm.transfer-plan' or p.get('version')!=1 or folder.name!='transfer-'+str(uuid.UUID(p['id'])):
        raise ValueError('Ugyldig overføringsplan')
    if p.get('role') not in ROLES:raise ValueError('Ukjent overføringsrolle')
    p['folder']=str(folder)
    p['target']=str(Path(p['parent'])/('DWM-overforing-'+p['id']))
    return p


def guard_plan(source,parent,target,base,protected):
    if not disjoint(source,target) or under(parent,source):
        raise ValueError('Kilde og mål overlapper (også via alias)')
    for p in protected:
        if not disjoint(target,p):
            raise ValueError('Mål overlapper et beskyttet Source/Work/arkivområde')
    if not disjoint(source,base) or not disjoint(target,base):
        raise ValueError('Kilde eller mål overlapper DWM-registeret')


def prepare(base,source,parent,*,role,profile='',selection=None,protected=(),
            cancelled=lambda:False,progress=lambda text:None,context=None):
    """Hash selected source files; do not create anything at the target."""
    base=directory(base);source=directory(source);parent=directory(parent)
    if role not in ROLES:raise ValueError('Velg et formål')
    selection=None if selection is None else tuple(selection)
    uid=str(uuid.uuid4());target=parent/('DWM-overforing-'+uid)
    guard_plan(source,parent,target,base,protected)
    if target.exists() or target.is_symlink():raise ValueError('Målet finnes allerede')
    folder=base/('transfer-'+uid);folder.mkdir()
    planlog=folder/'planlogg.jsonl'
    append_json(planlog,dict(utc=utc(),event='plan_start',transfer_id=uid,source=str(source),target=str(target)))
    dbpath=folder/'manifest.sqlite'
    total=count=dirs=0
    manifest=folder/'manifest.jsonl'
    try:
        with closing(connect(dbpath)) as db,db,manifest.open('x',encoding='utf-8',newline='\n') as out:
            db.execute('CREATE TABLE entries(relative TEXT PRIMARY KEY,kind TEXT,size INTEGER,mtime_ns INTEGER,device TEXT,inode TEXT,sha256 TEXT)')
            for rel,kind,st in select_entries(source,selection,cancelled):
                if kind=='file':
                    value,after=digest(source/safe_rel(rel),cancelled,source=True)
                    if signature(after)!=signature(st):raise ValueError('Kilde endret under planlegging: '+rel)
                    total+=st.st_size;count+=1
                else:value=None;dirs+=1
                row=dict(relative=rel,kind=kind,size=st.st_size if kind=='file' else 0,
                         mtime_ns=st.st_mtime_ns,device=str(st.st_dev),inode=str(st.st_ino),sha256=value)
                db.execute('INSERT INTO entries VALUES(?,?,?,?,?,?,?)',tuple(row.values()))
                out.write(json.dumps(row,ensure_ascii=False)+'\n')
                if kind=='file' and count%50==0:progress(f'Forhåndskontroll: {count} filer, {total} bytes')
            out.flush();os.fsync(out.fileno())
        check_cancel(cancelled)
        available=shutil.disk_usage(parent).free
        p=dict(schema='dwm.transfer-plan',version=1,id=uid,created=utc(),source=str(source),
               source_identity=identity(source.stat()),parent=str(parent),parent_identity=identity(parent.stat()),
               role=role,profile=str(profile),selection=list(selection) if selection is not None else None,
               protected=[str(Path(x).resolve()) for x in protected],files=count,dirs=dirs,bytes=total,
               free_at_plan=available,reserve=RESERVE,manifest_sha256=digest(manifest)[0],context=context or {})
        write_json(folder/'plan.json',p)
        append_json(planlog,dict(utc=utc(),event='plan_ready',transfer_id=uid,files=count,bytes=total))
        return load_plan(folder)
    except BaseException as exc:
        append_json(planlog,dict(utc=utc(),event='plan_failed',transfer_id=uid,error=str(exc)))
        # Incomplete local planning material is not a resumable transfer;
        # keep forensic files, but no plan.json and no target contents.
        raise


@contextmanager
def lock_plan(folder):
    path=folder/'runlock.sqlite'
    if path.exists() or path.is_symlink():existing_file(path)
    with closing(connect(path)) as db:
        try:db.execute('BEGIN IMMEDIATE')
        except sqlite3.OperationalError as exc:raise ValueError('Overføringen er allerede i bruk') from exc
        yield
        db.rollback()


def ensure_child(parent,name):
    parent=directory(parent)
    child=parent/name
    if not child.exists() and not child.is_symlink():child.mkdir()
    return directory(child)


def ensure_parent(root,relative):
    p=root
    for name in relative.parts[:-1]:p=ensure_child(p,name)
    return p


def check_source(source,row,cancelled):
    rel=safe_rel(row['relative']);path=source/rel
    directory(path.parent)
    if row['kind']=='dir':
        st=directory(path).stat()
        if identity(st)!=[row['device'],row['inode']]:raise ValueError('Kildemappen er byttet: '+row['relative'])
        return path
    expected=[row['device'],row['inode'],row['size'],row['mtime_ns']]
    actual,st=digest(path,cancelled,source=True)
    if signature(st)!=expected or actual!=row['sha256']:
        raise ValueError('Kilden er endret siden planlegging: '+row['relative'])
    return path


def robocopy_command(source,staging,log):
    executable=Path(os.environ.get('SystemRoot',r'C:\Windows'))/'System32'/'robocopy.exe'
    # Exact one filename, no recursive or destructive switches. /Z can
    # resume an interrupted staging-file transfer. /L is deliberately absent.
    return [str(executable),str(source.parent),str(staging),source.name,
            '/Z','/IS','/IT','/R:1','/W:2','/COPY:DAT','/DCOPY:DA','/XJ','/NP','/UNILOG+:'+str(log)]


def check_robocopy_return(code):
    if type(code) is not int or code<0 or code>=8:
        raise OSError('Robocopy returnerte '+str(code))


def robocopy(source,staging,log,cancelled):
    cmd=robocopy_command(source,staging,log)
    if not Path(cmd[0]).is_file():raise OSError('Robocopy finnes ikke i Windows System32')
    with subprocess.Popen(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                          creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) as proc:
        try:
            while proc.poll() is None:
                check_cancel(cancelled);time.sleep(.2)
        except BaseException:
            proc.terminate()
            try:proc.wait(timeout=5)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
            raise
        return proc.returncode


def python_copy(source,partial,cancelled):
    # A failed previous *private partial* may be replaced, never a published
    # file. Reject hardlinks and reparse points before truncation.
    if partial.exists() or partial.is_symlink():existing_file(partial)
    with source.open('rb') as src,partial.open('wb') as dst:
        while chunk:=src.read(BLOCK):
            check_cancel(cancelled);dst.write(chunk)
        dst.flush();os.fsync(dst.fileno())
    shutil.copystat(source,partial,follow_symlinks=False)


def publish_file(partial,destination):
    """Atomic no-overwrite publication on the same filesystem."""
    if destination.exists() or destination.is_symlink():raise FileExistsError(str(destination))
    if os.name=='nt':
        # Windows rename fails when the destination exists.
        partial.rename(destination)
    else:
        # POSIX rename replaces targets. An exclusive hardlink + unlink
        # has no replacement window; fail closed on unsupported filesystems.
        os.link(partial,destination)
        partial.unlink()


def target_root(p):
    parent=directory(p['parent']);target=Path(p['target'])
    if identity(parent.stat())!=p['parent_identity']:
        raise ValueError('Målets overordnede mappe har endret identitet')
    marker=target/'transfer.json'
    if not target.exists() and not target.is_symlink():
        target.mkdir()
        write_json(marker,dict(id=p['id'],manifest_sha256=p['manifest_sha256']))
    target=directory(target)
    existing_file(marker)
    if json.loads(marker.read_text(encoding='utf-8'))!=dict(id=p['id'],manifest_sha256=p['manifest_sha256']):
        raise ValueError('Målmappe tilhører ikke denne overføringen')
    payload=ensure_child(target,'payload')
    staging=ensure_child(target,'.pending')
    evidence=ensure_child(target,'evidence')
    return target,payload,staging,evidence


def validate_target(payload,db,cancelled,selection=None,scope='mål'):
    """Final exact inventory check, no unexpected entries, no missing dirs."""
    count=0
    for rel,kind,_ in select_entries(payload,selection,cancelled):
        row=db.execute('SELECT kind FROM entries WHERE relative=?',(rel,)).fetchone()
        if not row or row['kind']!=kind:raise ValueError('Uventet objekt i '+scope+': '+rel)
        count+=1
    expected=db.execute('SELECT count(*) FROM entries').fetchone()[0]
    if count!=expected:raise ValueError('Inventaret i '+scope+' er ufullstendig')


def run(folder,*,mode='auto',protected=(),cancelled=lambda:False,
        progress=lambda done,total,text:None,notify=lambda event,status,msg,attempt:None):
    """Each attempt has a new log; explicit retry re-verifies existing files."""
    if mode not in ('auto','python','robocopy'):raise ValueError('Ukjent kopieringsmotor')
    if mode=='robocopy' and os.name!='nt':raise ValueError('Robocopy krever Windows')
    p=load_plan(folder);folder=Path(p['folder'])
    with lock_plan(folder):
        attempt=str(uuid.uuid4());adir=folder/('attempt-'+attempt);adir.mkdir()
        log=adir/'kopilogg.jsonl'
        evidence=None;copied=reused=failed=processed=0;status='failed';error=''
        def event(kind,**fields):
            append_json(log,dict(utc=utc(),transfer_id=p['id'],attempt_id=attempt,event=kind,**fields))
        event('start',source=p['source'],target=p['target'],mode=mode,context=p['context'])
        def notify_safe(kind,state,message):
            try:
                if notify(kind,state,message,attempt) is False:raise OSError('Kontekstlogg kunne ikke lagres')
            except Exception as exc:event('context_log_error',error=str(exc))
        notify_safe('transfer.start','running',p['id'])
        try:
            source=directory(p['source']);parent=directory(p['parent'])
            if identity(source.stat())!=p['source_identity']:raise ValueError('Kilden har endret mappeidentitet')
            if identity(parent.stat())!=p['parent_identity']:raise ValueError('Målets overordnede mappe har endret identitet')
            guard_plan(source,parent,Path(p['target']),folder.parent,tuple(p['protected'])+tuple(protected))
            manifest=folder/'manifest.jsonl'
            if digest(manifest,cancelled)[0]!=p['manifest_sha256']:raise ValueError('Planmanifestet er endret')
            dbpath=folder/'manifest.sqlite';existing_file(dbpath)
            # Ensure the SQLite query index exactly reflects the immutable
            # manifest; never trust altered rows on resume.
            with closing(connect(dbpath)) as db:
                n=0
                with manifest.open(encoding='utf-8') as stream:
                    for line in stream:
                        check_cancel(cancelled);row=json.loads(line);safe_rel(row['relative'])
                        sql=db.execute('SELECT * FROM entries WHERE relative=?',(row['relative'],)).fetchone()
                        if not sql or dict(sql)!=row:raise ValueError('Indeks samsvarer ikke med manifest')
                        n+=1
                if db.execute('SELECT count(*) FROM entries').fetchone()[0]!=n:raise ValueError('Indeks inneholder ekstra rader')
                if db.execute("SELECT count(*) FROM entries WHERE kind='file'").fetchone()[0]!=p['files']:raise ValueError('Ugyldig antall filer')
                # Check required staging space conservatively; never estimate
                # already existing unverified files as successful.
                required=0
                for row in db.execute("SELECT * FROM entries WHERE kind='file'"):
                    destination=Path(p['target'])/'payload'/safe_rel(row['relative'])
                    if not destination.exists():required+=row['size']
                if shutil.disk_usage(parent).free<required+p['reserve']:
                    raise OSError('For lite ledig plass til gjenværende filer og reserve')
                target,payload,staging,evidence=target_root(p)
                destmanifest=evidence/'manifest.jsonl'
                if destmanifest.exists() or destmanifest.is_symlink():
                    if digest(destmanifest,cancelled)[0]!=p['manifest_sha256']:raise ValueError('Målmanifestet er endret')
                else:exclusive_copy(manifest,destmanifest)
                for row in db.execute("SELECT * FROM entries ORDER BY kind,relative"):
                    check_cancel(cancelled);rel=safe_rel(row['relative'])
                    if row['kind']=='file':progress(processed,p['files'],'Kontrollerer / kopierer '+row['relative'])
                    # Parent verification prevents writing through a substituted junction.
                    try:
                        src=check_source(source,row,cancelled)
                        if row['kind']=='dir':
                            ensure_parent(payload,rel);ensure_child(payload/rel.parent,rel.name)
                            continue
                        dest=ensure_parent(payload,rel)/rel.name
                        if dest.exists() or dest.is_symlink():
                            actual,_=digest(dest,cancelled)
                            if actual!=row['sha256']:raise ValueError('Eksisterende målfil avviker; beholdes urørt')
                            reused+=1;event('file_verified',relative=row['relative'],sha256=actual,action='reused')
                        else:
                            slot=ensure_child(staging,hashlib.sha256(row['relative'].encode()).hexdigest())
                            partial=slot/src.name
                            if partial.exists() or partial.is_symlink():existing_file(partial)
                            use_robo=(mode=='robocopy' or mode=='auto' and os.name=='nt' and row['size']>=ROBOCOPY_THRESHOLD)
                            code=None
                            if use_robo:
                                code=robocopy(src,slot,adir/'robocopy.log',cancelled)
                                event('robocopy_exit',relative=row['relative'],code=code)
                                check_robocopy_return(code)
                            else:python_copy(src,partial,cancelled)
                            actual,st=digest(partial,cancelled)
                            if actual!=row['sha256'] or st.st_size!=row['size']:raise ValueError('SHA-256/størrelse avviker i staging')
                            check_source(source,row,cancelled)
                            directory(dest.parent)
                            publish_file(partial,dest)
                            if digest(dest,cancelled)[0]!=row['sha256']:raise ValueError('SHA-256 avviker etter publisering')
                            copied+=1;event('file_verified',relative=row['relative'],sha256=actual,action='copied',
                                            engine='robocopy' if use_robo else 'python',return_code=code)
                    except InterruptedError:raise
                    except (OSError,ValueError,RuntimeError) as exc:
                        failed+=1;event('file_failed',relative=row['relative'],error=str(exc))
                    if row['kind']=='file':
                        processed+=1;progress(processed,p['files'],f'Verifisert {copied+reused}, feil {failed}')
                check_cancel(cancelled)
                if not failed:
                    validate_target(payload,db,cancelled)
                    validate_target(source,db,cancelled,p['selection'],scope='kilde')
                    # Dedicated final pass verifies both source and destination
                    # against the original frozen plan, including reused files.
                    for index,row in enumerate(db.execute("SELECT * FROM entries WHERE kind='file'"),1):
                        progress(index-1,p['files'],'Sluttkontroll '+row['relative'])
                        check_source(source,row,cancelled)
                        directory((payload/safe_rel(row['relative'])).parent)
                        if digest(payload/safe_rel(row['relative']),cancelled)[0]!=row['sha256']:
                            raise ValueError('Mål endret i sluttkontroll: '+row['relative'])
                    progress(p['files'],p['files'],'Sluttkontroll fullført')
                    status='verified'
                else:status='partial'
        except InterruptedError as exc:status='cancelled';error=str(exc)
        except Exception as exc:status='failed';error=str(exc)
        summary=dict(transfer_id=p['id'],attempt_id=attempt,utc=utc(),status=status,
                     selected=p['files'],copied=copied,reused=reused,failed=failed,processed=processed,
                     source=p['source'],target=p['target'],manifest_sha256=p['manifest_sha256'],
                     role=p['role'],antivirus='not_run',preservation_approval='not_granted',error=error)
        event('finish',**{k:v for k,v in summary.items() if k not in ('utc','transfer_id','attempt_id')})
        write_json(adir/'sammendrag.json',summary)
        # The local attempt is authoritative even if the destination vanished.
        warnings=[]
        try:
            from noark5_workflow.core.premis_logger import PremisProvenanceLogger
            from version import VERSION
            user=p['context'].get('user',{})
            premis=PremisProvenanceLogger(adir,Path(p['source']),VERSION,
                user_agent_identifier_type='user_id',user_agent_identifier_value=user.get('user_id',''),
                user_agent_name=user.get('name',''))
            op=SimpleNamespace(premis_event_type='Creation',premis_event_label='Verifisert overføring',
                definition=SimpleNamespace(operation_id=OPERATION_ID),
                premis_detail=lambda result,ctx:result.message)
            premis.record(op,SimpleNamespace(ok=status=='verified',message=f'{p["id"]} / {attempt}: {status}; manifest {p["manifest_sha256"]}'),None)
            provenance=premis.finalize(Path(p['source']))
            if not provenance:raise OSError('PREMIS kunne ikke ferdigstilles')
        except Exception as exc:
            warnings.append('PREMIS: '+str(exc));event('provenance_error',error=str(exc))
        try:
            if evidence is not None:
                directory(evidence)
                mirror=evidence/('attempt-'+attempt);mirror.mkdir()
                for f in adir.iterdir():
                    if f.is_file():exclusive_copy(f,mirror/f.name)
        except (OSError,ValueError) as exc:
            warnings.append('Kopiering av logg: '+str(exc));event('mirror_error',error=str(exc))
        notify_safe('transfer.finish','ok' if status=='verified' else 'error',f'{p["id"]} {status}: {copied+reused}/{p["files"]}; {error}')
        return summary|dict(log=str(log),local_summary=str(adir/'sammendrag.json'),warnings=warnings)


def record_job_history(p,summary):
    """Optional, explicitly selected existing Work; no workflow state changes."""
    context=p.get('context') or {}
    if not context.get('job_uid') or not context.get('work'):
        return
    from noark5_workflow.core.operation_history_a11 import OperationHistoryStore
    from noark5_workflow.core.result import OperationResult
    work=directory(context['work'])
    if identity(work.stat())!=context['work_identity']:
        raise ValueError('Arbeidsmappen har endret identitet')
    if not disjoint(work,p['source']) or not disjoint(work,p['target']):
        raise ValueError('Work overlapper fysisk kilde/mål')
    store=OperationHistoryStore(work,context['job_uid'])
    existing_file(work/'job.json')
    store._assert_owner()
    ensure_child(work,'run_history')
    if store.path.exists() or store.path.is_symlink():existing_file(store.path)
    evidence=ensure_child(ensure_child(work,'custom_work'),'transfers')
    attempt=evidence/('attempt-'+summary['attempt_id']);attempt.mkdir()
    local=Path(summary['local_summary']).parent
    for f in local.iterdir():
        if f.is_file():exclusive_copy(f,attempt/f.name)
    result=OperationResult(summary['status']=='verified',
        f"{summary['status']} · {summary['copied']+summary['reused']}/{summary['selected']} filer",
        data={'artifact_manifest':str(attempt/'sammendrag.json')},
        warnings=list(summary.get('warnings',[])),outputs=[str(attempt/'sammendrag.json'),str(attempt/'kopilogg.jsonl')])
    store.append(run_id=summary['attempt_id'],job_id=context.get('job_id',''),
        operation_id=OPERATION_ID,operation_name='Fysisk verifisert overføring',
        run_kind='subjob',execution_status='completed' if result.ok else 'exception',
        execution_ok=result.ok,message=result.message,warnings=result.warnings,result=result)


def latest_summary(p):
    folder=Path(p['folder'])
    summaries=[]
    for entry in folder.glob('attempt-*/sammendrag.json'):
        try:
            directory(entry.parent);existing_file(entry)
            row=json.loads(entry.read_text(encoding='utf-8'))
            if row['transfer_id']==p['id']:
                summaries.append(row|dict(log=str(entry.parent/'kopilogg.jsonl'),local_summary=str(entry)))
        except (OSError,ValueError,KeyError,TypeError):continue
    return max(summaries,key=lambda r:(r['utc'],Path(r['local_summary']).stat().st_mtime_ns),default=None)
