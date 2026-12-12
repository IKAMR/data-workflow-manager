"""Explicit local source verification and narrowly scoped executable engine QA.

No user-supplied XPath/XQuery is executed. Only fixed read-only probes whose
expressions are documented in the pinned KDRS reference files are used.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from lxml import etree

from app.context_log_v030_a18 import safe_path
from app.control_coverage_v030_a21 import source_inventory, version_order

MAX_XML = 32 * 1024 * 1024
MAX_XSD = 2 * 1024 * 1024


def inspect_schemas(schema_dir, version):
    """Match an explicitly selected bundle against upstream Git and archive bytes."""
    if not version_order(version):
        raise ValueError('Velg eksakt Noark-versjon')
    folder=safe_path(Path(schema_dir).absolute(),directory=True)
    if folder is None: raise ValueError('Utrygg skjemamappe')
    result=[]
    for f in source_inventory()['xsd']['files']:
        if '/v'+version+'/schemas/' not in f['path']: continue
        name=Path(f['path']).name
        p=safe_path(folder/name)
        digest=None
        if p is None:
            status='missing_or_unsafe'
        else:
            with p.open('rb') as stream: raw=stream.read(MAX_XSD+1)
            if len(raw)>MAX_XSD: status='over_limit'
            else:
                digest=sha256(raw).hexdigest()
                status=('exact_git_bytes' if digest==f['sha256'] else
                        'exact_original_archive_bytes' if digest==f['archive_sha256'] else 'unregistered_variant')
        result.append({'filename':name,'sha256':digest,'identity':status,'reference':f})
    return {'version':version,'files':result,'normative_validation':False,
            'addml':'example_reference_only','all_exact':len(result)==5 and all(x['identity'].startswith('exact_') for x in result)}


def validate_xml(schema_dir, version, schema_name, xml):
    """Opt-in bounded XSD control, using only pinned exact local schema bytes.

    All five reference files are copied to a private temporary directory;
    no caller-selected XSDs, external resolvers or original-file writes.
    """
    if schema_name not in ('arkivstruktur.xsd','endringslogg.xsd','loependeJournal.xsd','offentligJournal.xsd'):
        raise ValueError('Velg et kjent inngangsskjema')
    identity=inspect_schemas(schema_dir,version)
    if not identity['all_exact']: raise ValueError('Skjemabunten er ikke eksakt verifisert')
    path=safe_path(Path(xml).absolute())
    if path is None: raise ValueError('Utrygg XML-fil')
    with path.open('rb') as stream: raw=stream.read(MAX_XML+1)
    if len(raw)>MAX_XML:raise ValueError('XML over grensen for avgrenset XSD-kontroll')
    parser=etree.XMLParser(resolve_entities=False,no_network=True,load_dtd=False,huge_tree=False)
    root=etree.fromstring(raw,parser)
    if root.getroottree().docinfo.doctype:raise ValueError('DOCTYPE er ikke tillatt')
    with TemporaryDirectory(prefix='dwm-xsd-qa-') as temp:
        target=Path(temp)
        for f in identity['files']:
            source=safe_path(Path(schema_dir).absolute()/f['filename'])
            if source is None:raise ValueError('Skjemafil er endret/utilgjengelig')
            with source.open('rb') as stream: b=stream.read(MAX_XSD+1)
            if len(b)>MAX_XSD or sha256(b).hexdigest()!=f['sha256']:
                raise ValueError('Skjemafil endret under kontroll')
            (target/f['filename']).write_bytes(b)
        schema=etree.XMLSchema(etree.parse(str(target/schema_name),parser))
        valid=schema.validate(root)
        errors=[{'line':e.line,'column':e.column,'xpath':e.path,'domain':e.domain_name,'type':e.type_name,'message':e.message}
                for e in list(schema.error_log)[:500]]
        error_count=len(schema.error_log)
    return {'version':version,'schema':schema_name,'schema_bundle':identity['files'],
            'source_sha256':sha256(raw).hexdigest(),'execution':'performed','schema_valid':valid,
            'error_count':error_count,'errors':errors,'errors_truncated':error_count>len(errors),
            'normative_compliance':None,'depot_approval':None}


def inspect_addml(xml):
    """Inspect exact identity and declaration, not validate against unknown XSD."""
    path=safe_path(Path(xml).absolute())
    if path is None:raise ValueError('Utrygg ADDML-fil')
    with path.open('rb') as stream: raw=stream.read(MAX_XML+1)
    if len(raw)>MAX_XML:raise ValueError('ADDML over lesebegrensning')
    parser=etree.XMLParser(resolve_entities=False,no_network=True,load_dtd=False,huge_tree=False)
    root=etree.fromstring(raw,parser)
    if root.getroottree().docinfo.doctype:raise ValueError('DOCTYPE er ikke tillatt')
    digest=sha256(raw).hexdigest()
    refs=[{'version':f['version'],'reference':f,'identity':'exact_git_bytes' if digest==f['sha256'] else 'exact_original_archive_bytes'}
          for f in source_inventory()['addml']['examples'] if digest in (f['sha256'],f['archive_sha256'])]
    return {'sha256':digest,'root':root.tag,'schema_location':root.get('{http://www.w3.org/2001/XMLSchema-instance}schemaLocation'),
            'matching_examples':refs,'declared_noark_version':None,'schema_validation':None,
            'note':'Eksempellike bytes eller deklarasjon beviser ikke uttrekksversjon eller ADDML-gyldighet.'}


def compare_engines(xml):
    """Execute actual fixed partial probes with lxml and optional SaxonC.

    The same immutable, local-name-normalized bytes are used by both engines.
    This is not the original KDRS wrapper, a complete U1/U2 execution, or proof
    of namespace-sensitive or normative equivalence.
    """
    path=safe_path(Path(xml).absolute())
    if path is None: raise ValueError('Utrygg XML-kilde')
    with path.open('rb') as stream: raw=stream.read(MAX_XML+1)
    if len(raw)>MAX_XML: raise ValueError('XML over grensen for avgrenset motor-QA')
    parser=etree.XMLParser(resolve_entities=False,no_network=True,load_dtd=False,huge_tree=False)
    root=etree.fromstring(raw,parser)
    if root.getroottree().docinfo.doctype: raise ValueError('DOCTYPE er ikke tillatt i motor-QA')
    for element in root.iter():
        if isinstance(element.tag,str):
            element.tag=etree.QName(element).localname
    etree.cleanup_namespaces(root)
    normalized=etree.tostring(root,encoding='UTF-8')
    # Both engines parse the exact same normalized payload.
    tree=etree.fromstring(normalized,parser)
    probes=[
        ('Standard C01','count(//arkiv)',int(tree.xpath('count(//arkiv)'))),
        ('U01/N5.101','count(//arkivdel)',int(tree.xpath('count(//arkivdel)'))),
        ('U02/N5.102','//arkivdel/count(descendant::mappe)',
         [int(p.xpath('count(descendant::mappe)')) for p in tree.xpath('//arkivdel')]),
        # The original U2 label "Ekspedert" uses Utgår. Preserve both actual
        # expressions; don't correct historical source nor equate their counts.
        ('U02/N5.102 legacy etikett Ekspedert',
         "//arkivdel/count(descendant::registrering[journalstatus='Utgår'])",
         [int(p.xpath("count(descendant::registrering[journalstatus='Utgår'])")) for p in tree.xpath('//arkivdel')]),
        ('Separat sammenligningsuttrykk Ekspedert',
         "//arkivdel/count(descendant::registrering[journalstatus='Ekspedert'])",
         [int(p.xpath("count(descendant::registrering[journalstatus='Ekspedert'])")) for p in tree.xpath('//arkivdel')])]
    report={'source_sha256':sha256(raw).hexdigest(),'normalised_sha256':sha256(normalized).hexdigest(),
            'lxml_version':'.'.join(map(str,etree.LXML_VERSION)),'saxon_version':None,
            'saxon_state':'not_available','scope':'fixed_partial_probes','full_parity':False,'probes':[]}
    try:
        from saxonche import PySaxonProcessor
    except ImportError:
        for role,expr,value in probes:
            report['probes'].append({'role':role,'xpath':expr,'lxml':value,'saxon':None,'comparison':'not_run'})
        return report
    with PySaxonProcessor(license=False) as proc:
        xp=proc.new_xpath_processor()
        xp.set_context(xdm_item=proc.parse_xml(xml_text=normalized.decode('utf-8')))
        report['saxon_version']=proc.version
        report['saxon_state']='executed_partial'
        for role,expr,value in probes:
            try:
                res=xp.evaluate(expr)
                vals=[] if res is None else [int(res.item_at(i).string_value) for i in range(res.size)]
                actual=vals if isinstance(value,list) else (vals[0] if len(vals)==1 else None)
                status='match' if actual==value else 'mismatch'
            except Exception as exc:
                actual=None;status='error: '+str(exc)
            report['probes'].append({'role':role,'xpath':expr,'lxml':value,'saxon':actual,'comparison':status})
    return report


def main(argv=None):
    parser=argparse.ArgumentParser(description='Lokal Noark-kildeidentitet eller avgrenset Saxon/lxml-QA')
    sub=parser.add_subparsers(dest='command',required=True)
    s=sub.add_parser('schemas');s.add_argument('--directory',required=True);s.add_argument('--version',required=True,choices=['3.1','4.0','5.0'])
    x=sub.add_parser('engines');x.add_argument('--xml',required=True)
    a=sub.add_parser('addml');a.add_argument('--xml',required=True)
    v=sub.add_parser('validate');v.add_argument('--directory',required=True);v.add_argument('--version',required=True,choices=['3.1','4.0','5.0']);v.add_argument('--schema',required=True);v.add_argument('--xml',required=True)
    args=parser.parse_args(argv)
    data=(inspect_schemas(args.directory,args.version) if args.command=='schemas' else
          inspect_addml(args.xml) if args.command=='addml' else
          validate_xml(args.directory,args.version,args.schema,args.xml) if args.command=='validate' else compare_engines(args.xml))
    print(json.dumps(data,ensure_ascii=False,indent=2))
    return 0


if __name__=='__main__':
    raise SystemExit(main())
