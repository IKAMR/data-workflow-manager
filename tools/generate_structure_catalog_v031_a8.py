"""Extract a deliberately limited XSD particle reference from pinned source files."""
import hashlib
import json
from pathlib import Path
import sys
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / 'config/noark5/standards'
NS = {'xs': 'http://www.w3.org/2001/XMLSchema'}
BASES = ('arkiv','arkivdel','klassifikasjonssystem','klasse','mappe','registrering',
         'dokumentbeskrivelse','dokumentobjekt')


def generate(source_root):
    provenance = json.loads((CONFIG/'source_provenance_v1.json').read_text(encoding='utf-8'))['xsd']
    result = {'repository': provenance['repository'], 'commit': provenance['commit'], 'versions': {}}
    for entry in provenance['files']:
        if not entry['path'].endswith('/arkivstruktur.xsd'):
            continue
        raw = (Path(source_root)/entry['path']).read_bytes()
        if hashlib.sha256(raw).hexdigest() != entry['sha256']:
            raise ValueError('Kildehash avviker: '+entry['path'])
        root = etree.fromstring(raw, parser=etree.XMLParser(resolve_entities=False, no_network=True))
        types = {}
        for node in root.findall('xs:complexType', NS):
            name = node.get('name')
            ext = node.find('xs:complexContent/xs:extension', NS)
            parent = ext if ext is not None else node
            base = ext.get('base','') if ext is not None else ''
            # Only simple direct sequences, including direct choices. Never flatten
            # alternatives into mandatory separate fields.
            seq = parent.find('xs:sequence', NS)
            rows = []
            if seq is not None:
                for child in seq:
                    tag = etree.QName(child).localname if isinstance(child.tag,str) else ''
                    if tag == 'element':
                        items = [child]; choice = False
                    elif tag == 'choice':
                        items = child.findall('xs:element', NS); choice = True
                    else:
                        continue
                    for item in items:
                        if not item.get('name'):
                            continue
                        rows.append(dict(name=item.get('name'), type=item.get('type',''),
                            minimum=item.get('minOccurs','1'), maximum=item.get('maxOccurs','1'),
                            choice=choice, line=item.sourceline))
            types[name] = dict(base=base, fields=rows)
        selected = set(BASES)&types.keys()
        while True:
            added = {name for name,t in types.items() if t['base'] in selected}
            if added <= selected: break
            selected |= added
        result['versions'][entry['schema_version_attribute']] = {
            'path':entry['path'], 'sha256':entry['sha256'], 'namespace':entry['target_namespace'],
            'types':{name:types[name] for name in sorted(selected)}}
    return result


if __name__ == '__main__':
    output = CONFIG/'structure_fields_v031_a8.json'
    output.write_text(json.dumps(generate(sys.argv[1]),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
