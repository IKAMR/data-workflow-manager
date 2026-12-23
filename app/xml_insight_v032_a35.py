"""Search the existing A48 disposable XML projection, never the source on disk.
Exact QName paths (including M-ID mappings) and node identities survive minified XML.
"""
from __future__ import annotations

import re
from . import detail_viewer_v027_a48 as viewer
from .metadata_reference_v027_a49 import KINDS, NS, schema_reference

PAGE = 100
Q = '{'+NS+'}'
ARCHIVE = frozenset(Q+k for k in KINDS)


def local(tag):
    return tag.rsplit('}', 1)[-1]


def chain(conn, ident):
    out = []
    while ident:
        row = conn.execute('SELECT id,parent,label,kind,line FROM nodes WHERE id=?',(ident,)).fetchone()
        if row is None or len(out)>viewer.MAX_DEPTH:
            raise viewer.DetailError('Ugyldig XML-node')
        out.append(dict(row))
        ident = row['parent']
    return list(reversed(out))


def matching_ids(conn, system_id):
    # Only direct systemID in recognized archival owner, not references or extension fields.
    return [r[0] for r in conn.execute(
        'SELECT DISTINCT p.id FROM nodes n JOIN nodes p ON p.id=n.parent '
        'WHERE n.label=? AND n.kind=? AND n.value=? AND p.label IN ('+
        ','.join('?' for _ in ARCHIVE)+") AND (SELECT count(*) FROM nodes x WHERE x.parent=p.id AND x.label=? AND x.kind='element')=1", (Q+'systemID','element',system_id,*sorted(ARCHIVE),Q+'systemID'))]


def scope_node(conn, system_id, kind=''):
    ids = matching_ids(conn,system_id)
    if kind:
        ids=[i for i in ids if conn.execute('SELECT label FROM nodes WHERE id=?',(i,)).fetchone()[0]==Q+kind]
    if len(ids)!=1:
        raise viewer.DetailError('System-ID mangler eller er flertydig i valgt XML; avgrens med entydig objekt.')
    return ids[0]


def mid_paths(version, mid):
    if not re.fullmatch(r'M\d{3}',mid):
        raise viewer.DetailError('Oppgi M-ID som Mnnn.')
    schema=schema_reference(version)
    result=set()
    for (kind,path), declarations in schema.by_path.items():
        if {schema.types[d.type_name][0] for d in declarations}=={mid}:
            result.add((Q+kind,*(Q+x for x in path)))
    if not result:
        raise viewer.DetailError('Ingen entydig feltsti for valgt M-ID og Noark-versjon.')
    return result


def search_page(index, *, element='', value='', exact=False, system_id='', scope_kind='', mid='', version='', page=0, cancelled=None):
    if viewer.kind_for(index.ref.relative)!='xml' or not index.nodes:
        raise viewer.DetailError('XML-struktur er utilgjengelig.')
    if not any((element,value,system_id,mid)):
        raise viewer.DetailError('Oppgi minst ett XML-søkekriterium.')
    if page<0:raise viewer.DetailError('Ugyldig side')
    index.verify_live()
    paths=mid_paths(version,mid.upper()) if mid else None
    with index.connection(cancelled) as conn:
        conn.create_function('xml_local',1,local)
        # CTE restricts search to the exact identified subtree.
        prefix=''; args=[]
        if system_id:
            scope=scope_node(conn,system_id,scope_kind)
            prefix='WITH RECURSIVE scope(id) AS (SELECT ? UNION ALL SELECT n.id FROM nodes n JOIN scope s ON n.parent=s.id) '
            args.append(scope)
        where=["n.kind='element'"]
        if system_id:where.append('n.id IN (SELECT id FROM scope)')
        if element:
            where.append(('n.label' if element.startswith('{') else 'xml_local(n.label)')+'=?')
            args.append(element)
        if value:
            where.append('n.value=?' if exact else 'contains_fold(\'\',n.value,?)')
            args.append(value if exact else value.casefold())
        if paths:
            # Use exact qualified owner/relative path through the existing tree.
            def path_match(ident):
                # This uses the same read transaction; not source re-parsing.
                tags=tuple(r['label'] for r in chain(conn,ident))
                return int(any(tags[-len(p):]==p for p in paths))
            conn.create_function('xml_mid',1,path_match)
            where.append('n.label IN ('+','.join('?' for _ in {p[-1] for p in paths})+')')
            args.extend(sorted({p[-1] for p in paths}))
            where.append('xml_mid(n.id)=1')
        sql=' FROM nodes n WHERE '+' AND '.join(where)
        total=conn.execute(prefix+'SELECT count(*)'+sql,args).fetchone()[0]
        page=min(page,max(0,(total-1)//PAGE))
        rows=[]
        for r in conn.execute(prefix+'SELECT n.id,n.parent,n.label,n.line,substr(n.value,1,2000) AS value'+sql+
                              ' ORDER BY n.id LIMIT ? OFFSET ?',(*args,PAGE,page*PAGE)):
            row=dict(r)
            row['path']=' / '.join(local(x['label']) for x in chain(conn,row['id']))
            rows.append(row)
    index.verify_live()
    return dict(total=total,page=page,rows=rows)


def node_location(index, ident, cancelled=None):
    """Exact tree parent and sibling page, even if every node is on line 1."""
    with index.connection(cancelled) as conn:
        trail=chain(conn,ident)
        if not trail:raise viewer.DetailError('Ingen XML-node valgt')
        parent=trail[-1]['parent']
        pos=conn.execute('SELECT count(*) FROM nodes WHERE parent=? AND id<?',(parent,ident)).fetchone()[0]
        return parent,pos//viewer.TREE_PAGE


def archive_ref(snapshot, report_sha, cancelled=None):
    from .metadata_distribution_v027_a47 import bind
    binding=bind(snapshot,cancelled=cancelled)
    if binding.report_sha!=report_sha:
        raise viewer.DetailError('Depotrapporten er endret.')
    return viewer.source_ref(binding.work,'arkivstruktur.xml',binding.source_sha),binding.version


def readable_context(index, ident, *, cancelled=None, limit=100):
    """Readable, bounded projection of selected owner's XML (not serialized source).
    Exact node identity and ancestors remain available in the tree.
    """
    from xml.sax.saxutils import escape
    with index.connection(cancelled) as conn:
        trail=chain(conn,ident)
        if not trail:return ''
        owner=next((r for r in reversed(trail) if r['label'] in ARCHIVE),trail[-1])
        out=['Sti: '+' / '.join(local(x['label']) for x in trail),
             'Valgt node: '+str(ident)+' · Kildelinje: '+str(trail[-1]['line']),
             'Lesbar kontekst (avgrenset; originaltekst er autoritativ):','']
        root=owner['id'];remaining=limit
        def render(node,depth):
            nonlocal remaining
            if remaining<=0:return
            remaining-=1
            r=conn.execute('SELECT label,kind,substr(value,1,2000),length(value) FROM nodes WHERE id=?',(node,)).fetchone()
            name,kind,value,size=r
            name=local(name)
            pad='  '*depth
            if kind!='element':
                out.append(pad+name+' = '+escape(value));return
            attrs=[]
            for a in conn.execute("SELECT label,substr(value,1,200) FROM nodes WHERE parent=? AND kind='attributt' LIMIT 10",(node,)):
                attrs.append(' '+local(a[0])+'="'+escape(a[1],{'"':'&quot;'})+'"')
            text=escape(value)+( ' … [forkortet]' if size>len(value) else '')
            if node==ident:out.append(pad+'[Valgt element]')
            children=conn.execute("SELECT id,label FROM nodes WHERE parent=? AND kind='element' ORDER BY id LIMIT ?",(node,remaining+1)).fetchall()
            if not children:
                out.append(pad+'<'+name+''.join(attrs)+'>'+text+'</'+name+'>');return
            out.append(pad+'<'+name+''.join(attrs)+'>'+text)
            for child in children:
                if remaining<=0:break
                if depth>=3 or (child['label'] in ARCHIVE and child['id']!=ident):
                    out.append(pad+'  <'+local(child['label'])+'> … </'+local(child['label'])+'>');remaining-=1
                else:render(child['id'],depth+1)
            if remaining<=0:out.append(pad+'  … [avgrenset]')
            out.append(pad+'</'+name+'>')
        render(root,0)
        # Selected metadata may be deeper than the preview or beyond limit.
        selected=conn.execute('SELECT label,substr(value,1,8000),length(value) FROM nodes WHERE id=?',(ident,)).fetchone()
        if selected:out.extend(['','Valgt elements verdi:',selected[1]+(' … [forkortet]' if selected[2]>len(selected[1]) else '')])
        return '\n'.join(out)
