"""ET-Producer / ESSArch SIP/AIC XML profile and pre-publication verifier.

This is not the Arkade 5 DIAS_METS profile. EPP numeric log events are
validated as a separate profile, not against the DIAS-PREMIS event enum.
"""
from __future__ import annotations

import hashlib
import tarfile
from pathlib import Path
from uuid import uuid4

from lxml import etree as E

from version import APP_NAME, VERSION

METS = "http://www.loc.gov/METS/"
PREMIS = "http://arkivverket.no/standarder/PREMIS"
XLINK = "http://www.w3.org/1999/xlink"
XSI = "http://www.w3.org/2001/XMLSchema-instance"
PROFILE = "http://xml.ra.se/METS/RA_METS_eARD.xml"
SCHEMAS = Path(__file__).resolve().parent / "dias_schemas"
SCHEMA_HASHES = {
    "mets.xsd": "e94fa1f0a9fccda6ddcdf56a9361c058d32bc46d8b601d264d75fd43a9260a43",
    "DIAS_PREMIS.xsd": "5131975b732ca285dbb4dfdafd85dde122eb384db3984e9aec2598057671e017",
    "xlink.xsd": "f1f5bb6003165cdd8f6c1fcc32f8fd1f965e1681010f3b9806d9460bcffa8a3c",
}
NS = {"m": METS, "p": PREMIS, "x": XLINK}
# ET-Producer ordering is significant to legacy consumers.
AGENTS = (
    ("archivist_org", "ARCHIVIST", "ORGANIZATION", "", ""),
    ("system", "ARCHIVIST", "OTHER", "", "SOFTWARE"),
    ("system_version", "ARCHIVIST", "OTHER", "", "SOFTWARE"),
    ("archivist_type", "ARCHIVIST", "OTHER", "", "SOFTWARE"),
    ("creator", "CREATOR", "ORGANIZATION", "", ""),
    ("producer_org", "OTHER", "ORGANIZATION", "PRODUCER", ""),
    ("producer_person", "OTHER", "INDIVIDUAL", "PRODUCER", ""),
    ("producer_software", "OTHER", "OTHER", "PRODUCER", "SOFTWARE"),
    ("submitter_org", "OTHER", "ORGANIZATION", "SUBMITTER", ""),
    ("submitter_person", "OTHER", "INDIVIDUAL", "SUBMITTER", ""),
    ("owner_org", "IPOWNER", "ORGANIZATION", "", ""),
    ("preserver", "PRESERVATION", "ORGANIZATION", "", ""),
)
ALT_IDS = (("submission_agreement", "SUBMISSIONAGREEMENT"),
           ("period_start", "STARTDATE"), ("period_end", "ENDDATE"))


def sub(parent, tag, text=None, **attrs):
    element = E.SubElement(parent, E.QName(E.QName(parent).namespace, tag), **attrs)
    if text is not None:
        element.text = str(text)
    return element


def write(root, path):
    E.ElementTree(root).write(str(path), encoding="UTF-8", xml_declaration=True,
                             pretty_print=True)


def new_mets(ip, meta, created, document):
    root = E.Element(E.QName(METS, "mets"), nsmap={"mets": METS, "xlink": XLINK, "xsi": XSI},
                     PROFILE=PROFILE, LABEL=meta["label"], TYPE="SIP",
                     ID="ID" + str(uuid4()), OBJID="UUID:" + ip)
    schema_file = "info.xsd" if document == "info.xml" else "mets.xsd"
    root.set(E.QName(XSI, "schemaLocation"), METS + " http://schema.arkivverket.no/METS/" + schema_file)
    header = sub(root, "metsHdr", CREATEDATE=created, RECORDSTATUS="NEW")
    for key, role, typ, other_role, other_type in AGENTS:
        attrs = {"ROLE": role, "TYPE": typ}
        if other_role:
            attrs["OTHERROLE"] = other_role
        if other_type:
            attrs["OTHERTYPE"] = other_type
        sub(sub(header, "agent", **attrs), "name", meta[key])
    for key, kind in ALT_IDS:
        sub(header, "altRecordID", meta[key], TYPE=kind)
    sub(header, "metsDocumentID", document)
    return root


def file_attrs(item, ident):
    return {"MIMETYPE": item["mime"], "CHECKSUMTYPE": "SHA-256",
            "CHECKSUM": item["sha256"], "CREATED": item["mtime"],
            "SIZE": str(item["size"]), "ID": ident}


def file_entry(group, rel, item):
    ident = "ID" + str(uuid4())
    node = sub(group, "file", USE="Datafile", **file_attrs(item, ident))
    location = sub(node, "FLocat", LOCTYPE="URL")
    location.set(E.QName(XLINK, "href"), "file:" + rel)
    location.set(E.QName(XLINK, "type"), "simple")
    return ident


def struct_map(root, ids, premis_id=None):
    box = sub(sub(root, "structMap"), "div", LABEL="Package")
    attrs = {"ADMID": "amdSec001"} if premis_id else {}
    description = sub(box, "div", LABEL="Content Description", **attrs)
    if premis_id:
        sub(description, "fptr", FILEID=premis_id)
    data = sub(box, "div", LABEL="Datafiles", **attrs)
    for ident in ids:
        sub(data, "fptr", FILEID=ident)


def write_inner_mets(path, ip, meta, created, inventory, premis_info):
    root = new_mets(ip, meta, created, "mets.xml")
    amd = sub(root, "amdSec", ID="amdSec001")
    provenance = sub(amd, "digiprovMD", ID="digiprovMD001")
    ident = "ID" + str(uuid4())
    md = sub(provenance, "mdRef", MDTYPE="PREMIS", LOCTYPE="URL",
             **file_attrs(premis_info, ident))
    md.set(E.QName(XLINK, "href"), "file:administrative_metadata/premis.xml")
    md.set(E.QName(XLINK, "type"), "simple")
    group = sub(sub(root, "fileSec"), "fileGrp", ID="fgrp001", USE="FILES")
    ids = [file_entry(group, rel, item) for rel, item in inventory.items()]
    struct_map(root, ids, ident)
    write(root, path)


def write_info(path, ip, meta, created, tar_info):
    root = new_mets(ip, meta, created, "info.xml")
    group = sub(sub(root, "fileSec"), "fileGrp", ID="fgrp001", USE="FILES")
    ident = file_entry(group, ip + ".tar", tar_info)
    struct_map(root, [ident])
    write(root, path)


def new_premis():
    root = E.Element(E.QName(PREMIS, "premis"), nsmap={"premis": PREMIS, "xsi": XSI, "xlink": XLINK}, version="2.0")
    root.set(E.QName(XSI, "schemaLocation"), PREMIS + " http://schema.arkivverket.no/PREMIS/v2.0/DIAS_PREMIS.xsd")
    return root


def identifier(parent, kind, value):
    node = sub(parent, kind + "Identifier")
    sub(node, kind + "IdentifierType", "NO/RA")
    sub(node, kind + "IdentifierValue", value)
    return node


def obj(root, value, full=False):
    node = sub(root, "object")
    node.set(E.QName(XSI, "type"), "premis:file")
    identifier(node, "object", value)
    if full:
        sub(sub(node, "preservationLevel"), "preservationLevelValue", "full")
    return node


def characteristics(node, fmt, info=None):
    ch = sub(node, "objectCharacteristics")
    sub(ch, "compositionLevel", "0")
    if info is not None:
        fix = sub(ch, "fixity")
        sub(fix, "messageDigestAlgorithm", "SHA-256")
        sub(fix, "messageDigest", info["sha256"])
        sub(fix, "messageDigestOriginator", APP_NAME + " " + VERSION)
        sub(ch, "size", info["size"])
    sub(sub(sub(ch, "format"), "formatDesignation"), "formatName", fmt)


def relationship(node, parent_id):
    rel = sub(node, "relationship")
    sub(rel, "relationshipType", "structural")
    sub(rel, "relationshipSubType", "is part of")
    ref = sub(rel, "relatedObjectIdentification")
    sub(ref, "relatedObjectIdentifierType", "NO/RA")
    sub(ref, "relatedObjectIdentifierValue", parent_id)


def write_premis(path, ip, inventory):
    root = new_premis()
    package = obj(root, ip, full=True)
    characteristics(package, "tar")
    sub(sub(package, "storage"), "storageMedium", APP_NAME)
    for rel, info in inventory.items():
        node = obj(root, ip + "/" + rel)
        characteristics(node, Path(rel).suffix.lstrip(".") or "unknown", info)
        location = sub(sub(node, "storage"), "contentLocation")
        sub(location, "contentLocationType", "SIP")
        sub(location, "contentLocationValue", ip)
        relationship(node, ip)
    agent = sub(root, "agent")
    identifier(agent, "agent", "DataWorkflowManager")
    sub(agent, "agentName", APP_NAME + " " + VERSION)
    sub(agent, "agentType", "software")
    write(root, path)


def write_log(path, ip, aic, meta, created, username, outer):
    root = new_premis()
    node = obj(root, ip, full=True)
    for kind, value in (("aic_object", aic if outer else ""),
                        ("createdate", created), ("archivist_organization", meta["archivist_org"]),
                        ("label", meta["label"]), ("iptype", "SIP")):
        prop = sub(node, "significantProperties")
        sub(prop, "significantPropertiesType", kind)
        sub(prop, "significantPropertiesValue", value)
    characteristics(node, "tar")
    sub(sub(node, "storage"), "storageMedium", "Preservation platform ESSArch")
    relationship(node, aic if outer else "")
    event = sub(root, "event")
    identifier(event, "event", str(uuid4()))
    sub(event, "eventType", "20000" if outer else "10000")
    sub(event, "eventDateTime", created)
    sub(event, "eventDetail", "Created log circular" if outer else "Log circular created")
    outcome = sub(event, "eventOutcomeInformation")
    sub(outcome, "eventOutcome", "0")
    sub(sub(outcome, "eventOutcomeDetail"), "eventOutcomeDetailNote", "Success to create logfile")
    identifier(event, "linkingAgent", username)
    identifier(event, "linkingObject", ip)
    write(root, path)


def _check_cancel(cancelled):
    if cancelled and cancelled():
        raise RuntimeError("Operasjonen ble avbrutt.")


def digest_stream(stream, cancelled=None):
    sha = hashlib.sha256()
    size = 0
    while True:
        _check_cancel(cancelled)
        chunk = stream.read(4 * 1024 * 1024)
        if not chunk:
            return sha.hexdigest(), size
        sha.update(chunk)
        size += len(chunk)


def verify_schema_resources():
    for name, expected in SCHEMA_HASHES.items():
        if hashlib.sha256((SCHEMAS / name).read_bytes()).hexdigest() != expected:
            raise ValueError("DIAS-skjemafilen avviker fra verifisert referanse: " + name)


class _OfflineResolver(E.Resolver):
    def resolve(self, url, public_id, context):
        if url == "http://www.loc.gov/standards/xlink/xlink.xsd":
            return self.resolve_filename(str(SCHEMAS / "xlink.xsd"), context)
        raise OSError("Ikke tillatt ekstern XSD-referanse: " + url)


def _schema(name):
    # Parse local bytes; resolver permits only the pinned XLink dependency.
    parser = E.XMLParser(no_network=True, resolve_entities=False, load_dtd=False)
    parser.resolvers.add(_OfflineResolver())
    return E.XMLSchema(E.fromstring((SCHEMAS / name).read_bytes(), parser))


def _xml(data):
    parser = E.XMLParser(no_network=True, resolve_entities=False, load_dtd=False)
    root = E.fromstring(data, parser)
    if root.getroottree().docinfo.doctype:
        raise ValueError("DOCTYPE er ikke tillatt i pakkens metadata.")
    return root


def _require(condition, message):
    if not condition:
        raise ValueError("DIAS-verifikasjon: " + message)


def _value(node, xpath):
    return node.xpath("string(" + xpath + ")", namespaces=NS)


def _validate_log(root, ip, aic, outer, warnings=None):
    _require(root.tag == E.QName(PREMIS, "premis") and root.get("version") == "2.0", "ugyldig loggprofil")
    _require(len(root.xpath("p:object", namespaces=NS)) == 1 and len(root.xpath("p:event", namespaces=NS)) == 1, "loggobjekt/hendelse")
    _require(_value(root, "p:object/p:objectIdentifier/p:objectIdentifierValue") == ip, "logg IP-UUID")
    props = {}
    for p in root.xpath("p:object/p:significantProperties", namespaces=NS):
        k = _value(p, "p:significantPropertiesType")
        _require(k not in props, "duplikat i loggegenskaper")
        props[k] = _value(p, "p:significantPropertiesValue")
    _require(set(props) == {"aic_object", "createdate", "archivist_organization", "label", "iptype"}, "loggegenskaper")
    _require(props["iptype"] == "SIP" and props["aic_object"] == (aic if outer else ""), "logg AIC/SIP")
    _require(_value(root, "p:object/p:relationship/p:relatedObjectIdentification/p:relatedObjectIdentifierValue") == (aic if outer else ""), "loggrelasjon")
    _require(_value(root, "p:event/p:eventType") == ("20000" if outer else "10000"), "EPP-hendelseskode")
    _require(_value(root, "p:event/p:linkingObjectIdentifier/p:linkingObjectIdentifierValue") == ip, "logghendelse IP")
    if not _value(root, "p:event/p:linkingAgentIdentifier/p:linkingAgentIdentifierValue"):
        if warnings is None:
            _require(False, "manglende loggaktør")
        else:
            warnings.append(("Ytre" if outer else "Indre") + " EPP-logg mangler linkingAgentIdentifier.")
    _require(_value(root, "p:event/p:eventOutcomeInformation/p:eventOutcome") == "0", "loggutfall")
    return props


def _mets_inventory(root, expected, outer=False):
    refs = root.xpath("m:fileSec/m:fileGrp/m:file | m:amdSec/m:digiprovMD/m:mdRef", namespaces=NS)
    seen = set()
    for node in refs:
        href = node.xpath(".//@x:href", namespaces=NS)
        _require(len(href) == 1 and href[0].startswith("file:"), "ugyldig METS-filreferanse")
        path = href[0][5:]
        _require(path in expected and path not in seen, "manglende/duplisert METS-fil: " + path)
        sha, size = expected[path]
        _require(node.get("CHECKSUMTYPE") == "SHA-256" and node.get("CHECKSUM") == sha and node.get("SIZE") == str(size), "METS-sjekksum/størrelse: " + path)
        seen.add(path)
    _require(seen == set(expected), "ufullstendig METS-inventar")
    ids = root.xpath("//@ID")
    refs_ids = root.xpath("//m:fptr/@FILEID", namespaces=NS)
    _require(len(ids) == len(set(ids)) and len(refs_ids) == len(refs) and set(refs_ids) == {n.get("ID") for n in refs}, "METS structMap/fptr")
    _require(len(root.xpath("m:metsHdr/m:agent", namespaces=NS)) == len(AGENTS), "METS-agentantall")
    _require(root.xpath("m:metsHdr/m:altRecordID/@TYPE", namespaces=NS) == [kind for _, kind in ALT_IDS], "METS avtale/periode")


def _verify_package(aic_path, *, cancelled=None, progress=None, external=False):
    """Strictly verify the DWM/ET-Producer reference profile, not an EPP ingest.

    Never extracts files or reads external XSD URLs. The legacy info.xml
    namespace is tested against the pinned ETP METS schema (not the unknown
    deployed EPP info.xsd). Numeric log events are checked separately.
    """
    aic_path = Path(aic_path)
    warnings = [] if external else None
    verify_schema_resources()
    mets_schema = _schema("mets.xsd")
    premis_schema = _schema("DIAS_PREMIS.xsd")
    outer = _xml((aic_path / "info.xml").read_bytes())
    mets_schema.assertValid(outer)
    ip = outer.get("OBJID", "").removeprefix("UUID:")
    # Validate before using IDs as filesystem components.
    from uuid import UUID
    _require(str(UUID(ip)) == ip and str(UUID(aic_path.name)) == aic_path.name, "ugyldig UUID")
    tar_path = aic_path / ip / "content" / (ip + ".tar")
    _require(outer.get("TYPE") == "SIP" and outer.get("PROFILE") == PROFILE, "ytre SIP/METS-profil")
    if progress:
        progress(0.0, "Verifiserer TAR-sjekksum")
    with tar_path.open("rb") as stream:
        tar_digest, tar_size = digest_stream(stream, cancelled)
    _mets_inventory(outer, {ip + ".tar": (tar_digest, tar_size)}, outer=True)
    outer_props = _validate_log(_xml((aic_path / ip / "log.xml").read_bytes()), ip, aic_path.name, True, warnings)
    actual = {}
    docs = {}
    dirs = set()
    required_xml = {"mets.xml", "administrative_metadata/premis.xml", "log.xml"}
    with tarfile.open(tar_path, "r:") as archive:
        for member in archive:
            _check_cancel(cancelled)
            name = member.name.rstrip("/")
            if name == ip and member.isdir():
                dirs.add("")
                continue
            _require(name.startswith(ip + "/"), "TAR-medlem utenfor IP-roten")
            rel = name[len(ip)+1:]
            _require(all(p not in ("", ".", "..") for p in rel.split("/")) and "\\" not in rel, "ugyldig TAR-sti")
            _require(rel not in actual and (rel not in dirs or member.isdir()), "duplisert TAR-medlem: " + rel)
            if member.isdir():
                dirs.add(rel)
                continue
            _require(member.isfile(), "ikke ordinær TAR-fil: " + rel)
            with archive.extractfile(member) as stream:
                if rel in required_xml:
                    data = stream.read()
                    docs[rel] = _xml(data)
                    actual[rel] = (hashlib.sha256(data).hexdigest(), len(data))
                else:
                    actual[rel] = digest_stream(stream, cancelled)
            _require(actual[rel][1] == member.size, "TAR-filstørrelse: " + rel)
            if progress and len(actual) % 100 == 0:
                progress(0.5, f"Verifisert {len(actual)} TAR-filer")
    _require(any(p.startswith("content/") for p in actual), "pakken mangler arkivinnhold")
    for directory in ("content", "administrative_metadata", "administrative_metadata/repository_operations", "descriptive_metadata"):
        if directory not in dirs and external:
            warnings.append("Ingen eksplisitt TAR-katalog: " + directory)
        else:
            _require(directory in dirs, "manglende TAR-mappe: " + directory)
    _require(required_xml <= docs.keys(), "manglende XML i TAR")
    for rel in ("mets.xsd", "administrative_metadata/DIAS_PREMIS.xsd"):
        if external and rel not in actual:
            warnings.append("XSD ikke vedlagt: " + rel)
        elif external and actual[rel][0] != SCHEMA_HASHES[rel.rsplit("/", 1)[-1]]:
            warnings.append("Vedlagt XSD avviker fra DWM-referansen: " + rel)
        else:
            _require(rel in actual and actual[rel][0] == SCHEMA_HASHES[rel.rsplit("/", 1)[-1]], "XSD i TAR avviker: " + rel)
    inner, premis = docs["mets.xml"], docs["administrative_metadata/premis.xml"]
    mets_schema.assertValid(inner)
    premis_schema.assertValid(premis)
    _require(inner.get("OBJID") == outer.get("OBJID") and inner.get("TYPE") == "SIP" and inner.get("PROFILE") == PROFILE and inner.get("LABEL") == outer.get("LABEL"), "indre/ytre METS-identitet")
    def header_values(root):
        return [(node.tag, dict(node.attrib), node.xpath("string(.)").strip())
                for node in root.xpath("m:metsHdr/m:agent | m:metsHdr/m:altRecordID", namespaces=NS)]
    _require(header_values(inner) == header_values(outer), "indre/ytre METS-agenter eller periode avviker")
    _mets_inventory(inner, {k: v for k, v in actual.items() if k != "mets.xml"})
    inner_props = _validate_log(docs["log.xml"], ip, aic_path.name, False, warnings)
    for field in ("label", "archivist_organization", "iptype"):
        _require(inner_props[field] == outer_props[field], "indre/ytre logg: " + field)
    expected = {k: v for k, v in actual.items() if k not in ("mets.xml", "administrative_metadata/premis.xml")}
    seen = set()
    package_count = 0
    for obj_node in premis.xpath("p:object", namespaces=NS):
        ident = _value(obj_node, "p:objectIdentifier/p:objectIdentifierValue")
        if ident == ip:
            package_count += 1
            _require(_value(obj_node, "p:objectCharacteristics/p:format/p:formatDesignation/p:formatName") == "tar", "PREMIS pakkeobjekt")
            continue
        _require(ident.startswith(ip + "/"), "PREMIS objekt-ID")
        rel = ident[len(ip)+1:]
        _require(rel in expected and rel not in seen, "PREMIS filobjekt: " + rel)
        sha, size = expected[rel]
        _require(_value(obj_node, ".//p:messageDigestAlgorithm") == "SHA-256" and _value(obj_node, ".//p:messageDigest") == sha and _value(obj_node, ".//p:size") == str(size), "PREMIS sjekksum/størrelse: " + rel)
        _require(_value(obj_node, ".//p:relatedObjectIdentifierValue") == ip and _value(obj_node, ".//p:contentLocationValue") == ip, "PREMIS IP-relasjon: " + rel)
        seen.add(rel)
    _require(package_count == 1 and seen == set(expected), "ufullstendig PREMIS-inventar")
    if progress:
        progress(1.0, "Pakke verifisert lokalt")
    result = {"profile": "KDRS/EPP SIP/AIC", "aic_uuid": aic_path.name, "ip_uuid": ip,
            "tar_sha256": tar_digest, "tar_size": tar_size, "tar_files": len(actual),
            "mets_files": len(actual) - 1, "premis_files": len(seen),
            "schema": "ETP METS + DIAS PREMIS 2.0; EPP-loggregler",
            "epp_ingest_verified": False}

    if external:
        result["profile_warnings"] = warnings
    return result


def validate_epp_package(aic_path, *, cancelled=None, progress=None):
    """Strict DWM production check. Never relax based on external input."""
    return _verify_package(aic_path, cancelled=cancelled, progress=progress)


def inspect_external_package(aic_path, *, cancelled=None, progress=None):
    """Read-only ET/SWM reference profile check; not general DIAS or EPP approval."""
    return _verify_package(aic_path, cancelled=cancelled, progress=progress, external=True)
