"""Healthcare property set ("hcbom:") for CycloneDX CBOM, plus an adapter.

A CBOM (CycloneDX Cryptographic Bill of Materials, spec 1.6+) lists
cryptographic assets as components of type "cryptographic-asset". It does not
say how long the protected data stays sensitive, how much harm exposure would
cause, or whether the vendor controls the cryptography. We carry those facts
as CycloneDX `properties` (name/value string pairs) under the `hcbom:`
prefix. The prefix is OURS and is not registered with the CycloneDX property
taxonomy; registering it is an open item.

One component = one "crypto usage point": a system's key exchange or
signature use that could be mitigated as a unit.

Command line:  python -m pqcplan.cbom --write-schema
               python -m pqcplan.cbom --enrich SCANNER_CBOM.json TABLE.csv OUT.json
               python -m pqcplan.cbom FILE.json   (validate and summarise)
"""

import json
import re
import sys
from pathlib import Path

from .model import Asset

BASE = Path(__file__).resolve().parent.parent
SCHEMA_PATH = BASE / "schemas" / "hcbom-properties.schema.json"
PREFIX = "hcbom:"
SPEC_VERSIONS = ("1.6", "1.7")

NUMBER = r"^[0-9]+(\.[0-9]+)?$"
INTEGER = r"^[0-9]+$"
BOOL = r"^(true|false)$"

# name -> (required, pattern or enum list, description)
PROPERTY_SPECS = {
    "system-category": (True, None,
        "Kind of hospital system, e.g. ehr_core, pacs_archive, imaging_modality."),
    "crypto-role": (False, ["kex", "sig"],
        "kex = confidentiality via key exchange; sig = authenticity via signatures. "
        "Derived from cryptoProperties when absent."),
    "data-lifetime-years": (True, NUMBER,
        "Years the data protected by this asset stays sensitive."),
    "harm-weight": (True, NUMBER,
        "Relative harm if exposed (unitless, > 0); calibrate per organisation."),
    "migration-complexity": (True, INTEGER,
        "Relative effort to change this asset, integer 1-10."),
    "vendor-control": (True, ["operator", "vendor-blocked"],
        "Whether the operator can change the cryptography or the vendor controls it."),
    "vendor-delay-years": (False, NUMBER,
        "Extra years before a vendor-controlled change could be available."),
    "retention-floor-years": (False, NUMBER,
        "Shortest the data lifetime can be reduced to (e.g. legal retention)."),
    "contains-phi": (False, BOOL, "Whether protected health information is involved."),
    "regulatory-regime": (False, None, "Free text, e.g. HIPAA, GDPR."),
}

KEX_PRIMITIVES = {"key-agree", "kem", "pke", "ke"}
SIG_PRIMITIVES = {"signature"}


class CBOMError(ValueError):
    pass


def properties_dict(component):
    """Collect hcbom: properties of a component as {short_name: value}."""
    out = {}
    for prop in component.get("properties", []):
        name = prop.get("name", "")
        if name.startswith(PREFIX):
            out[name[len(PREFIX):]] = prop.get("value")
    return out


def validate_properties(props, where="component"):
    """Check an {short_name: value} mapping against PROPERTY_SPECS. Returns errors."""
    errors = []
    for name, (required, rule, _) in PROPERTY_SPECS.items():
        if name not in props:
            if required:
                errors.append(f"{where}: missing required property {PREFIX}{name}")
            continue
        value = props[name]
        if not isinstance(value, str):
            errors.append(f"{where}: {PREFIX}{name} must be a string, got {type(value).__name__}")
        elif isinstance(rule, list):
            if value not in rule:
                errors.append(f"{where}: {PREFIX}{name}={value!r} not in {rule}")
        elif rule is not None and not re.match(rule, value):
            errors.append(f"{where}: {PREFIX}{name}={value!r} does not match {rule}")
    for name in props:
        if name not in PROPERTY_SPECS:
            errors.append(f"{where}: unknown property {PREFIX}{name}")
    if not errors and not 1 <= int(props["migration-complexity"]) <= 10:
        errors.append(f"{where}: {PREFIX}migration-complexity must be 1-10")
    return errors


def build_schema():
    """JSON Schema (2020-12) for the {short_name: value} mapping of hcbom: properties."""
    properties = {}
    for name, (_, rule, description) in PROPERTY_SPECS.items():
        entry = {"type": "string", "description": description}
        if isinstance(rule, list):
            entry["enum"] = rule
        elif rule:
            entry["pattern"] = rule
        properties[name] = entry
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "https://example.invalid/schemas/hcbom-properties.schema.json",
        "title": "Healthcare property set (hcbom:) for CycloneDX CBOM components",
        "description": "Validates the mapping from short property name (without the "
                       "'hcbom:' prefix) to string value, built from a component's "
                       "`properties` array.",
        "type": "object",
        "properties": properties,
        "required": [n for n, (req, _, _) in PROPERTY_SPECS.items() if req],
        "additionalProperties": False,
    }


def write_schema(path=SCHEMA_PATH):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(build_schema(), f, indent=2)
        f.write("\n")


def derive_role(component):
    """kex or sig from hcbom:crypto-role, else from cryptoProperties."""
    props = properties_dict(component)
    if "crypto-role" in props:
        return props["crypto-role"]
    crypto = component.get("cryptoProperties") or {}
    kind = crypto.get("assetType")
    if kind == "algorithm":
        primitive = (crypto.get("algorithmProperties") or {}).get("primitive")
        if primitive in KEX_PRIMITIVES:
            return "kex"
        if primitive in SIG_PRIMITIVES:
            return "sig"
    elif kind == "certificate":
        return "sig"
    elif kind == "protocol":
        return "kex"
    raise CBOMError(
        f"{component.get('bom-ref', component.get('name'))}: cannot derive role; "
        f"set {PREFIX}crypto-role")


def inventory_from_cbom(document):
    """Build a list of Asset from a CBOM dict. Raises CBOMError on problems.

    Only components of type "cryptographic-asset" that carry hcbom: properties
    become assets; other components are ignored.
    """
    if document.get("bomFormat") != "CycloneDX":
        raise CBOMError("not a CycloneDX document")
    if str(document.get("specVersion")) not in SPEC_VERSIONS:
        raise CBOMError(f"specVersion must be one of {SPEC_VERSIONS}")
    assets, errors = [], []
    for comp in document.get("components", []):
        if comp.get("type") != "cryptographic-asset":
            continue
        props = properties_dict(comp)
        if not props:
            continue
        ref = comp.get("bom-ref") or comp.get("name") or "?"
        errs = validate_properties(props, ref)
        if errs:
            errors.extend(errs)
            continue
        try:
            role = derive_role(comp)
        except CBOMError as e:
            errors.append(str(e))
            continue
        life = float(props["data-lifetime-years"])
        floor = min(float(props.get("retention-floor-years", "0")), life)
        assets.append(Asset(
            asset_id=ref,
            category=props["system-category"],
            role=role,
            data_lifetime_years=life,
            weight=float(props["harm-weight"]),
            complexity=int(props["migration-complexity"]),
            vendor_blocked=props["vendor-control"] == "vendor-blocked",
            retention_floor_years=floor,
        ))
    if errors:
        raise CBOMError("; ".join(errors))
    if not assets:
        raise CBOMError("no cryptographic-asset components with hcbom: properties")
    return assets


def _prop(name, value):
    return {"name": PREFIX + name, "value": str(value)}


def inventory_to_cbom(assets, serial_number=None):
    """Export assets as a CBOM document (spec 1.6) using the hcbom: set."""
    components = []
    for a in assets:
        primitive = "key-agree" if a.role == "kex" else "signature"
        props = [
            _prop("system-category", a.category),
            _prop("crypto-role", a.role),
            _prop("data-lifetime-years", a.data_lifetime_years),
            _prop("harm-weight", a.weight),
            _prop("migration-complexity", a.complexity),
            _prop("vendor-control", "vendor-blocked" if a.vendor_blocked else "operator"),
            _prop("retention-floor-years", a.retention_floor_years),
        ]
        components.append({
            "type": "cryptographic-asset",
            "bom-ref": a.asset_id,
            "name": f"{a.asset_id} {a.category}",
            "cryptoProperties": {
                "assetType": "algorithm",
                "algorithmProperties": {"primitive": primitive},
            },
            "properties": props,
        })
    doc = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.6",
        "version": 1,
        "metadata": {"properties": [
            {"name": "hcbom:synthetic", "value": "true"},
        ]},
        "components": components,
    }
    if serial_number:
        doc["serialNumber"] = serial_number
    return doc


def enrich_cbom(document, rows):
    """Add hcbom: properties to components of a CBOM made by any scanner.

    `rows` is a list of dicts: {"bom-ref": ..., "<short property name>": value, ...}
    (for example read from a CSV filled in by hospital staff). Existing hcbom:
    properties of the same name are replaced. Returns (new_document, report)
    where report lists unmatched rows and crypto components that got no row.
    The input is not modified.
    """
    import copy
    doc = copy.deepcopy(document)
    by_ref = {r["bom-ref"]: r for r in rows}
    seen = set()
    for comp in doc.get("components", []):
        ref = comp.get("bom-ref")
        row = by_ref.get(ref)
        if row is None:
            continue
        seen.add(ref)
        props = [p for p in comp.get("properties", [])
                 if not (p.get("name", "").startswith(PREFIX)
                         and p["name"][len(PREFIX):] in row)]
        for name, value in row.items():
            if name != "bom-ref" and value not in (None, ""):
                props.append(_prop(name, value))
        comp["properties"] = props
    report = {
        "unmatched_rows": sorted(set(by_ref) - seen),
        "crypto_components_without_row": sorted(
            c.get("bom-ref", c.get("name", "?")) for c in doc.get("components", [])
            if c.get("type") == "cryptographic-asset" and c.get("bom-ref") not in by_ref),
    }
    return doc, report


def main(argv):
    if argv[:1] in (["--help"], ["-h"]):
        print(__doc__)
        return 0
    if len(argv) == 4 and argv[0] == "--enrich":
        import csv
        with open(argv[1], encoding="utf-8") as f:
            doc = json.load(f)
        with open(argv[2], newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        doc, report = enrich_cbom(doc, rows)
        with open(argv[3], "w", encoding="utf-8") as f:
            json.dump(doc, f, indent=2)
            f.write("\n")
        print(json.dumps(report, indent=2))
        return 0
    if argv[:1] == ["--write-schema"]:
        write_schema()
        print("Wrote", SCHEMA_PATH)
        return 0
    if len(argv) == 1:
        with open(argv[0], encoding="utf-8") as f:
            assets = inventory_from_cbom(json.load(f))
        print(f"OK: {len(assets)} assets,",
              sum(a.vendor_blocked for a in assets), "vendor-blocked")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
