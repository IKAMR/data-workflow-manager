"""Local, explicitly populated volume and delivery inventory; never writes Source."""
from __future__ import annotations

from contextlib import closing
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import sqlite3
import stat
import uuid


def utc():
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class Volume:
    root: str
    client: str
    identity: str = ''
    serial: str = ''
    label: str = ''
    filesystem: str = ''
    capacity: int | None = None
    free: int | None = None
    status: str = 'unknown'
    kind: str = 'unknown'


def windows_roots():
    """Get logical drive letters without enumerating directory content."""
    if os.name != 'nt':
        return []
    from app.client_drive_mapping_v030_a14 import WindowsDriveBackend
    mask = WindowsDriveBackend().kernel.GetLogicalDrives()
    if not mask:
        raise OSError('Kunne ikke lese Windows-stasjoner')
    return [chr(65+i)+':\\' for i in range(26) if mask & (1 << i)]


def probe(root):
    """Metadata only; a GUID is client-local, UNC identifies a logical share."""
    root = os.path.abspath(os.fspath(root))
    client = socket.gethostname()
    identity = serial = label = filesystem = ''
    kind = 'unknown'
    capacity = free = None
    if os.name == 'nt':
        import ctypes as c
        from ctypes import wintypes as w
        from app.client_drive_mapping_v030_a14 import WindowsDriveBackend
        backend = WindowsDriveBackend()
        k = backend.kernel
        mount = c.create_unicode_buffer(32768)
        fn = k.GetVolumePathNameW
        fn.argtypes = [w.LPCWSTR,w.LPWSTR,w.DWORD]; fn.restype = w.BOOL
        if fn(root,mount,len(mount)):
            root = mount.value
        elif not os.path.isdir(root):
            return Volume(root,client,status='unavailable')
        kind = {2:'removable',3:'fixed',4:'network',5:'optical',6:'ram'}.get(k.GetDriveTypeW(root),'unknown')
        if kind == 'network':
            try:
                drive = os.path.splitdrive(root)[0]
                share = backend.network_share(drive) if len(drive)==2 else drive
                if share.startswith('\\\\'):
                    identity = 'unc:'+share.rstrip('\\').casefold()
            except (OSError,RuntimeError):
                pass
        else:
            guid = c.create_unicode_buffer(1024)
            fn = k.GetVolumeNameForVolumeMountPointW
            fn.argtypes=[w.LPCWSTR,w.LPWSTR,w.DWORD];fn.restype=w.BOOL
            if fn(root,guid,len(guid)):
                identity='guid:'+client.casefold()+':'+guid.value.casefold()
        name, fs = c.create_unicode_buffer(256), c.create_unicode_buffer(256)
        number = w.DWORD()
        fn = k.GetVolumeInformationW
        fn.argtypes=[w.LPCWSTR,w.LPWSTR,w.DWORD,c.POINTER(w.DWORD),c.POINTER(w.DWORD),c.POINTER(w.DWORD),w.LPWSTR,w.DWORD];fn.restype=w.BOOL
        if fn(root,name,len(name),c.byref(number),None,None,fs,len(fs)):
            serial=f'{number.value:08X}';label=name.value;filesystem=fs.value
    try:
        if not os.path.isdir(root):
            raise OSError('not available')
        usage=shutil.disk_usage(root)
        capacity,free=usage.total,usage.free
        state='available'
    except OSError:
        state='unavailable'
    return Volume(root,client,identity,serial,label,filesystem,capacity,free,state,kind)


class Registry:
    """SQLite runtime data, separate from Work and source; no implicit remaps."""
    def __init__(self,path):
        self.path=Path(path)
        self.path.parent.mkdir(parents=True,exist_ok=True)
        with closing(self.connect()) as db, db:
            db.executescript('''
            CREATE TABLE IF NOT EXISTS volumes(
              id TEXT PRIMARY KEY, identity TEXT NOT NULL, serial TEXT, label TEXT,
              filesystem TEXT, kind TEXT, capacity INTEGER, free INTEGER,
              last_seen TEXT NOT NULL);
            CREATE UNIQUE INDEX IF NOT EXISTS volume_identity ON volumes(identity) WHERE identity<>'';
            CREATE TABLE IF NOT EXISTS mounts(
              client TEXT NOT NULL, root TEXT NOT NULL, volume_id TEXT NOT NULL REFERENCES volumes(id),
              status TEXT NOT NULL, observed TEXT NOT NULL,
              PRIMARY KEY(client,root));
            CREATE TABLE IF NOT EXISTS aliases(
              identity TEXT PRIMARY KEY, volume_id TEXT NOT NULL REFERENCES volumes(id),
              confirmed TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS deliveries(
              id TEXT PRIMARY KEY, volume_id TEXT NOT NULL REFERENCES volumes(id),
              relative TEXT NOT NULL, label TEXT NOT NULL, registered TEXT NOT NULL,
              UNIQUE(volume_id,relative));
            CREATE TABLE IF NOT EXISTS inventories(
              id TEXT PRIMARY KEY, delivery_id TEXT NOT NULL REFERENCES deliveries(id),
              observed TEXT NOT NULL, hashed INTEGER NOT NULL, count INTEGER NOT NULL,
              bytes INTEGER NOT NULL, errors INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS files(
              inventory_id TEXT NOT NULL REFERENCES inventories(id),
              relative TEXT NOT NULL, size INTEGER, mtime_ns INTEGER, sha256 TEXT, error TEXT,
              PRIMARY KEY(inventory_id,relative));
            ''')

    def connect(self):
        db=sqlite3.connect(self.path)
        db.row_factory=sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        return db

    def observe(self, v):
        """Known identity only; never match by drive letter or serial alone."""
        with closing(self.connect()) as db, db:
            old=db.execute('SELECT * FROM mounts WHERE client=? AND root=?',(v.client,v.root)).fetchone()
            if v.status!='available':
                if old:
                    db.execute('UPDATE mounts SET status=?,observed=? WHERE client=? AND root=?',
                               (v.status,utc(),v.client,v.root))
                return None
            row=db.execute('SELECT volume_id AS id FROM aliases WHERE identity=?',(v.identity,)).fetchone()
            if not row:
                row=db.execute("SELECT id FROM volumes WHERE identity=? AND identity<>''",(v.identity,)).fetchone()
            if not v.identity:
                # Unverified paths are displayed, but cannot receive delivery links.
                if old:
                    db.execute('UPDATE mounts SET status=?,observed=? WHERE client=? AND root=?',
                               ('unknown',utc(),v.client,v.root))
                return None
            vid=row['id'] if row else str(uuid.uuid4())
            db.execute('''INSERT INTO volumes VALUES(?,?,?,?,?,?,?,?,?)
              ON CONFLICT(id) DO UPDATE SET serial=excluded.serial,label=excluded.label,
              filesystem=excluded.filesystem,kind=excluded.kind,capacity=excluded.capacity,
              free=excluded.free,last_seen=excluded.last_seen''',
                       (vid,v.identity,v.serial,v.label,v.filesystem,v.kind,v.capacity,v.free,utc()))
            db.execute('''INSERT INTO mounts VALUES(?,?,?,?,?)
              ON CONFLICT(client,root) DO UPDATE SET volume_id=excluded.volume_id,
              status=excluded.status,observed=excluded.observed''',
                       (v.client,v.root,vid,v.status,utc()))
            return vid

    def mark_unobserved(self,client,roots):
        """Only call after a complete discovery of this client's drive letters."""
        with closing(self.connect()) as db, db:
            for r in db.execute('SELECT root FROM mounts WHERE client=?',(client,)).fetchall():
                if len(r['root'])==3 and r['root'][1:]==':\\' and r['root'] not in roots:
                    db.execute("UPDATE mounts SET status='unavailable',observed=? WHERE client=? AND root=?",
                               (utc(),client,r['root']))

    def mounts(self):
        with closing(self.connect()) as db:
            rows=[dict(r) for r in db.execute('SELECT m.*,v.identity,v.serial,v.label,v.filesystem,v.kind,v.capacity,v.free FROM mounts m JOIN volumes v ON v.id=m.volume_id ORDER BY m.client,m.root')]
            for row in db.execute('SELECT * FROM volumes WHERE id NOT IN (SELECT volume_id FROM mounts) AND identity NOT IN (SELECT identity FROM aliases)'):
                rows.append(dict(row)|dict(client='–',root='–',status='unavailable',volume_id=row['id']))
            return rows

    def candidates(self,v):
        if not v.identity.startswith('guid:') or not v.serial or not v.filesystem:
            return []
        with closing(self.connect()) as db:
            return [dict(r) for r in db.execute(
                "SELECT * FROM volumes WHERE serial=? AND filesystem=? AND identity<>? AND identity LIKE 'guid:%' AND identity NOT IN (SELECT identity FROM aliases) ORDER BY last_seen DESC",
                (v.serial,v.filesystem,v.identity))]

    def confirm_identity(self,v,previous_id):
        """Explicit cross-client confirmation; serial is only a candidate gate."""
        if v.status!='available' or previous_id not in {r['id'] for r in self.candidates(v)}:
            raise ValueError('Ingen samsvarende kandidat med serienummer og filsystem')
        with closing(self.connect()) as db, db:
            current=db.execute('SELECT volume_id FROM aliases WHERE identity=?',(v.identity,)).fetchone()
            if current:
                if current[0]==previous_id:return previous_id
                raise ValueError('Identiteten er allerede knyttet til et annet volum')
            row=db.execute('SELECT id FROM volumes WHERE identity=?',(v.identity,)).fetchone()
            if row:
                if db.execute('SELECT 1 FROM deliveries WHERE volume_id=?',(row[0],)).fetchone():
                    raise ValueError('Begge volumregister har leveranser; avklar konflikten manuelt')
                if db.execute('SELECT 1 FROM aliases WHERE volume_id=?',(row[0],)).fetchone():
                    raise ValueError('Ny identitet har allerede andre aliaser')
            db.execute('INSERT INTO aliases VALUES(?,?,?)',(v.identity,previous_id,utc()))
        return self.observe(v)

    def deliveries(self,vid):
        with closing(self.connect()) as db:
            return [dict(r) for r in db.execute('SELECT * FROM deliveries WHERE volume_id=? ORDER BY relative',(vid,))]

    def register(self,v,folder,label):
        vid=self.observe(v)
        if not vid or not v.identity:
            raise ValueError('Volumidentitet er ukjent; ingen kobling opprettes')
        root=Path(v.root).resolve(strict=True); target=Path(folder).resolve(strict=True)
        if not target.is_dir():
            raise ValueError('Velg en eksisterende leveransemappe')
        relative=target.relative_to(root).as_posix()
        with closing(self.connect()) as db, db:
            row=db.execute('SELECT id FROM deliveries WHERE volume_id=? AND relative=?',(vid,relative)).fetchone()
            if row: return row['id']
            did=str(uuid.uuid4())
            db.execute('INSERT INTO deliveries VALUES(?,?,?,?,?)',(did,vid,relative,label.strip() or target.name,utc()))
            return did

    def inventory(self,did,v,*,hash_files=False,cancelled=lambda:False):
        """Explicit recursive inventory; no following links or reparse directories.
        Transaction rollback on cancel; per-file errors retained. Never edits files.
        """
        vid=self.observe(v)
        if not vid: raise ValueError('Volumidentitet ukjent')
        with closing(self.connect()) as db, db:
            d=db.execute('SELECT * FROM deliveries WHERE id=? AND volume_id=?',(did,vid)).fetchone()
            if not d: raise ValueError('Leveransen tilhører ikke det verifiserte volumet')
            root=Path(v.root).resolve(strict=True)
            folder=root/d['relative']
            # Refuse a substituted directory or reparse point on the registered path.
            cursor=root
            for component in Path(d['relative']).parts:
                cursor=cursor/component
                info=cursor.lstat()
                if stat.S_ISLNK(info.st_mode) or getattr(info,'st_file_attributes',0)&0x400:
                    raise ValueError('Registrert leveransesti inneholder lenke/reparse-punkt')
            folder=folder.resolve(strict=True)
            folder.relative_to(root)
            if self.path.resolve().is_relative_to(folder):
                raise ValueError('Inventarmappen inneholder selve registerdatabasen')
            if not folder.is_dir(): raise ValueError('Leveransemappen mangler')
            iid=str(uuid.uuid4());count=total=errors=0
            db.execute('INSERT INTO inventories VALUES(?,?,?,?,?,?,?)',(iid,did,utc(),int(hash_files),0,0,0))
            def check():
                if cancelled(): raise InterruptedError('Inventering avbrutt')
            def record(path,size=None,mtime=None,digest=None,error=None):
                nonlocal count,total,errors
                count+=int(size is not None and not error);total+=size if size is not None and not error else 0
                errors+=int(bool(error))
                db.execute('INSERT INTO files VALUES(?,?,?,?,?,?)',(iid,path.relative_to(folder).as_posix(),size,mtime,digest,error))
            stack=[folder]
            root_dev=folder.stat().st_dev
            while stack:
                check(); path=stack.pop()
                try:
                    st=path.lstat()
                    if stat.S_ISLNK(st.st_mode) or getattr(st,'st_file_attributes',0)&0x400 or st.st_dev!=root_dev:
                        record(path,error='Lenke/reparse-punkt/annet volum utelatt');continue
                    if stat.S_ISDIR(st.st_mode):
                        with os.scandir(path) as entries:
                            for entry in entries:
                                check();stack.append(Path(entry.path))
                    elif stat.S_ISREG(st.st_mode):
                        digest=None
                        if hash_files:
                            h=hashlib.sha256()
                            with path.open('rb') as f:
                                while chunk:=f.read(1024*1024):
                                    check();h.update(chunk)
                            after=path.stat()
                            if (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns)!=(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns):
                                record(path,error='Filen endret under lesing');continue
                            digest=h.hexdigest()
                        record(path,st.st_size,st.st_mtime_ns,digest)
                    else: record(path,error='Ikke ordinær fil')
                except InterruptedError: raise
                except OSError as exc: record(path,error=str(exc))
            check()
            db.execute('UPDATE inventories SET count=?,bytes=?,errors=? WHERE id=?',(count,total,errors,iid))
            return dict(id=iid,count=count,bytes=total,errors=errors)

    def history(self,did):
        with closing(self.connect()) as db:
            return [dict(r) for r in db.execute('SELECT * FROM inventories WHERE delivery_id=? ORDER BY observed DESC',(did,))]

    def page(self,iid,offset=0,limit=200):
        with closing(self.connect()) as db:
            return [dict(r) for r in db.execute(
                'SELECT relative,size,mtime_ns,sha256,error FROM files WHERE inventory_id=? ORDER BY relative LIMIT ? OFFSET ?',
                (iid,min(500,max(1,int(limit))),max(0,int(offset))))]

    def export_catalog(self):
        """Portable metadata only; does not export local mappings or file inventories."""
        with closing(self.connect()) as db:
            payload=dict(schema='dwm.volume-catalog',version=1,
                volumes=[dict(r) for r in db.execute('SELECT * FROM volumes WHERE identity NOT IN (SELECT identity FROM aliases)')],
                deliveries=[dict(r) for r in db.execute('SELECT * FROM deliveries')])
        target=self.path.parent/('volume-catalog-'+uuid.uuid4().hex+'.json')
        with target.open('x',encoding='utf-8') as f:json.dump(payload,f,ensure_ascii=False,indent=2)
        return target

    def import_catalog(self,path):
        """Validate all rows; any conflict rolls back. No automatic mapping."""
        from pathlib import PurePosixPath, PureWindowsPath
        p=Path(path)
        if p.stat().st_size>50*1024*1024:raise ValueError('Katalogfilen er for stor')
        data=json.loads(p.read_text(encoding='utf-8'))
        if not isinstance(data,dict) or data.get('schema')!='dwm.volume-catalog' or data.get('version')!=1:
            raise ValueError('Ukjent katalogformat')
        vkeys=('id','identity','serial','label','filesystem','kind','capacity','free','last_seen')
        dkeys=('id','volume_id','relative','label','registered')
        with closing(self.connect()) as db, db:
            for v in data['volumes']:
                if set(v)!=set(vkeys) or not all(isinstance(v[k],str) for k in vkeys if k not in ('capacity','free')):
                    raise ValueError('Ugyldig volumrad')
                uuid.UUID(v['id'])
                if not v['identity'].startswith(('guid:','unc:')):raise ValueError('Ukjent volumidentitet')
                for k in ('capacity','free'):
                    if v[k] is not None and (type(v[k]) is not int or v[k]<0):raise ValueError('Ugyldig kapasitet')
                same=db.execute('SELECT id FROM volumes WHERE identity=?',(v['identity'],)).fetchone()
                alias=db.execute('SELECT volume_id FROM aliases WHERE identity=?',(v['identity'],)).fetchone()
                other=db.execute('SELECT identity FROM volumes WHERE id=?',(v['id'],)).fetchone()
                if alias or (same and same[0]!=v['id']) or (other and other[0]!=v['identity']):
                    raise ValueError('Volumkonflikt; ingen katalogdata importert')
                if not same:db.execute('INSERT INTO volumes VALUES(?,?,?,?,?,?,?,?,?)',tuple(v[k] for k in vkeys))
            for d in data['deliveries']:
                if set(d)!=set(dkeys) or not all(isinstance(d[k],str) for k in dkeys):raise ValueError('Ugyldig leveranserad')
                uuid.UUID(d['id']);uuid.UUID(d['volume_id'])
                rel=d['relative'];pos=PurePosixPath(rel);win=PureWindowsPath(rel)
                if not rel or pos.is_absolute() or win.drive or win.root or '..' in pos.parts or chr(92) in rel or ':' in rel:
                    raise ValueError('Ugyldig relativ leveransesti')
                old=db.execute('SELECT * FROM deliveries WHERE id=? OR (volume_id=? AND relative=?)',
                    (d['id'],d['volume_id'],rel)).fetchall()
                if old:
                    if len(old)!=1 or any(old[0][k]!=d[k] for k in ('id','volume_id','relative','label')):
                        raise ValueError('Leveransekonflikt; ingen katalogdata importert')
                else:db.execute('INSERT INTO deliveries VALUES(?,?,?,?,?)',tuple(d[k] for k in dkeys))
        return len(data['volumes']),len(data['deliveries'])
