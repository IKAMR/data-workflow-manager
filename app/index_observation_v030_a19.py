"""Client-local last-observed index status; never evidence or a start permit."""
import json
import hashlib
from pathlib import Path
import sqlite3
from contextlib import closing

from app.index_policy_v027_a54 import DEFAULT
from app.index_status_v027_a55 import Observation
from app.run_request_audit_v018_a9 import default_diagnostic_path

MAX_ROWS = 5000


def policy_key(limits):
    return hashlib.sha256(json.dumps((limits or DEFAULT).as_dict(),sort_keys=True,separators=(',',':')).encode()).hexdigest()


def display(observation, current_key=''):
    label=observation.label.replace('Gjennomgått – med feil','Fullført med ekstraksjonsfeil')
    if observation.kind=='execution' and label!='Pågår':label='Kjøring: '+label
    if observation.historical:label='Sist kontrollert (historisk): '+label
    if observation.policy_key and current_key and observation.policy_key!=current_key:
        label+=' · endret policy'
    return label


class Store:
    def __init__(self, path=None):
        self.path=Path(path) if path is not None else default_diagnostic_path().parent/'index_observations.sqlite'

    def _open(self):
        from app.detail_viewer_v027_a48 import linked
        if any(linked(p) for p in (self.path,*self.path.parents)) or any(linked(Path(str(self.path)+suffix)) for suffix in ('-wal','-shm','-journal')):
            raise ValueError('Utrygg lokal indeksstatusfil')
        self.path.parent.mkdir(parents=True,exist_ok=True)
        conn=sqlite3.connect(self.path,timeout=1)
        try:
            conn.execute('''CREATE TABLE IF NOT EXISTS observations (
                uid TEXT, work TEXT, op TEXT, label TEXT, detail TEXT, checked TEXT,
                report TEXT, revision TEXT, policy TEXT, kind TEXT,
                PRIMARY KEY(uid,work,op,report,revision,policy,kind))''')
            conn.execute('''CREATE TABLE IF NOT EXISTS observation_summary (
                uid TEXT, work TEXT, op TEXT, report TEXT, revision TEXT,
                policy TEXT, kind TEXT, checked TEXT, summary TEXT,
                PRIMARY KEY(uid,work,op,report,revision,policy,kind,checked))''')
            conn.commit()
            return conn
        except Exception:
            conn.close()
            raise

    def load(self):
        if not self.path.is_file():return {}
        with closing(self._open()) as conn:
            rows=conn.execute('''SELECT o.uid,o.work,o.op,o.label,o.detail,o.checked,o.report,o.revision,o.policy,o.kind,s.summary
                FROM observations o LEFT JOIN observation_summary s USING(uid,work,op,report,revision,policy,kind,checked)
                ORDER BY o.checked DESC,o.rowid DESC LIMIT ?''', (MAX_ROWS,))
            latest={}
            for uid,work,op,label,detail,checked,report,revision,policy,kind,summary in rows:
                try:
                    summary=json.loads(summary) if summary and len(summary)<=16000 else None
                    if not isinstance(summary,dict): summary=None
                except (ValueError,TypeError): summary=None
                latest.setdefault(((uid,work),op),Observation(label,detail,checked,report,revision,policy,kind,True,summary))
            return latest

    def remember(self, identity, operation, obs):
        if not all(identity) or obs.historical or obs.label=='Pågår':return
        # Local diagnostic status, not contents/paths of individual documents.
        with closing(self._open()) as conn, conn:
            conn.execute('''INSERT INTO observations(uid,work,op,label,detail,checked,report,revision,policy,kind) VALUES(?,?,?,?,?,?,?,?,?,?)
              ON CONFLICT(uid,work,op,report,revision,policy,kind) DO UPDATE SET label=excluded.label,detail=excluded.detail,
              checked=excluded.checked,report=excluded.report,revision=excluded.revision,
              policy=excluded.policy,kind=excluded.kind WHERE excluded.checked>=observations.checked''',
              (*identity,operation,obs.label[:500],obs.detail[:16000],obs.checked_at,
               obs.report_sha256,obs.revision,obs.policy_key,obs.kind))
            if obs.summary is not None:
                conn.execute('INSERT OR REPLACE INTO observation_summary VALUES(?,?,?,?,?,?,?,?,?)',
                             (*identity,operation,obs.report_sha256,obs.revision,obs.policy_key,obs.kind,obs.checked_at,json.dumps(obs.summary,ensure_ascii=False)))
            conn.execute('DELETE FROM observations WHERE rowid IN (SELECT rowid FROM observations ORDER BY checked DESC,rowid DESC LIMIT -1 OFFSET ?)',(MAX_ROWS,))
            conn.execute('''DELETE FROM observation_summary AS s WHERE NOT EXISTS (
                SELECT 1 FROM observations o WHERE o.uid=s.uid AND o.work=s.work AND o.op=s.op
                AND o.report=s.report AND o.revision=s.revision AND o.policy=s.policy AND o.kind=s.kind AND o.checked=s.checked)''')
