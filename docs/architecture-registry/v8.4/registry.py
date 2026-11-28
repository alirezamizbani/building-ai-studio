"""Index and reproduce the pinned Building AI Studio V8.4 flowchart."""

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "MASTER-V8.4.txt"
REGISTRY = ROOT / "registry.json"
SHA256 = "1cc7704152f6f1e3c91f9b36e19fe22202185aa56cac7232d364bccd0ee050bd"

IDENTIFIER = r"[A-Za-z0-9_]+"
SUBGRAPH = re.compile(rf'subgraph ({IDENTIFIER})\["(.*)"\]')
NODE = re.compile(rf'({IDENTIFIER})(\[|\{{)"(.*)"(\]|\}})')
EDGE = re.compile(rf'\s*(<-->|-\.->|-->)(?:\|([^|]*)\|)?\s+({IDENTIFIER})')
CLASS_DEF = re.compile(rf'classDef ({IDENTIFIER}) (.+)')
CLASS = re.compile(rf'class ({IDENTIFIER}(?:,{IDENTIFIER})*) ({IDENTIFIER})')


def classify(statement):
    """Parse one non-layout statement from the V8.4 Mermaid dialect."""
    if statement == "flowchart TB":
        return {"kind": "flowchart", "direction": "TB"}
    if statement == "end":
        return {"kind": "end"}
    if statement.startswith("%%"):
        return {"kind": "comment", "text": statement[2:]}
    if match := SUBGRAPH.fullmatch(statement):
        return {"kind": "subgraph", "id": match[1], "label": match[2]}
    if match := NODE.fullmatch(statement):
        shape = {"[": ("]", "rectangle"), "{": ("}", "diamond")}
        closing, name = shape[match[2]]
        if match[4] != closing:
            raise ValueError("mismatched node delimiters")
        return {"kind": "node", "id": match[1], "shape": name, "label": match[3]}
    if match := CLASS_DEF.fullmatch(statement):
        return {"kind": "class_def", "name": match[1], "style": match[2]}
    if match := CLASS.fullmatch(statement):
        return {"kind": "class", "ids": match[1].split(","), "name": match[2]}
    if match := re.match(IDENTIFIER, statement):
        source = match[0]
        offset = match.end()
        links = []
        while edge := EDGE.match(statement, offset):
            operator, label, target = edge.groups()
            links.append({"source": source, "target": target, "operator": operator, "label": label})
            source = target
            offset = edge.end()
        if links and offset == len(statement):
            return {"kind": "edges", "links": links}
    raise ValueError(f"unsupported statement: {statement}")


def parse(source):
    """Preserve source lines and index the diagram in source order."""
    records = []
    scope = []
    symbols = {}
    classes = set()
    references = []
    class_references = []
    for number, raw in enumerate(source.decode("utf-8").splitlines(keepends=True), 1):
        statement = raw.strip()
        try:
            item = classify(statement) if statement else {"kind": "blank"}
            kind = item["kind"]
            if kind == "end":
                item["id"] = scope.pop()
            record = {"line": number, "scope": "/".join(scope), **item, "raw": raw}
            records.append(record)
            if kind in ("node", "subgraph"):
                identifier = item["id"]
                if identifier in symbols:
                    raise ValueError(f"duplicate diagram ID {identifier}")
                symbols[identifier] = kind
            if kind == "subgraph":
                scope.append(item["id"])
            if kind == "edges":
                for link in item["links"]:
                    references.extend((number, link[key]) for key in ("source", "target"))
            if kind == "class_def":
                if item["name"] in classes:
                    raise ValueError(f"duplicate class {item['name']}")
                classes.add(item["name"])
            if kind == "class":
                references.extend((number, identifier) for identifier in item["ids"])
                class_references.append((number, item["name"]))
        except IndexError as exc:
            raise ValueError(f"line {number}: unexpected subgraph end") from exc
        except ValueError as exc:
            raise ValueError(f"line {number}: {exc}") from exc
    if scope:
        raise ValueError(f"unclosed subgraphs: {scope}")
    if not records or records[0]["kind"] != "flowchart":
        raise ValueError("missing flowchart header")
    if sum(item["kind"] == "flowchart" for item in records) != 1:
        raise ValueError("duplicate flowchart header")
    for number, identifier in references:
        if identifier not in symbols:
            raise ValueError(f"line {number}: undefined diagram ID {identifier}")
    for number, name in class_references:
        if name not in classes:
            raise ValueError(f"line {number}: undefined class {name}")
    modules = [f"M{number:02}" for number in range(1, 11)]
    for identifier in modules:
        if symbols.get(identifier) != "subgraph":
            raise ValueError(f"missing module {identifier}")
    counts = Counter(item["kind"] for item in records)
    return {
        "schema_version": 1,
        "architecture_version": "8.4",
        "source_sha256": hashlib.sha256(source).hexdigest(),
        "counts": {
            "nodes": counts["node"],
            "edges": sum(len(item["links"]) for item in records if item["kind"] == "edges"),
            "subgraphs": counts["subgraph"],
            "class_definitions": counts["class_def"],
            "class_assignments": counts["class"],
        },
        "statements": records,
    }


def encode(registry):
    """Serialize the registry with stable key order and LF line endings."""
    metadata = {key: value for key, value in registry.items() if key != "statements"}
    header = json.dumps(metadata, ensure_ascii=False, indent=2)[:-2]
    statements = ",\n".join(
        "    " + json.dumps(item, ensure_ascii=False) for item in registry["statements"]
    )
    return f'{header},\n  "statements": [\n{statements}\n  ]\n}}\n'.encode()


def generate(registry):
    """Emit Mermaid bytes after checking the registry against its typed records."""
    source = "".join(item["raw"] for item in registry["statements"]).encode()
    if hashlib.sha256(source).hexdigest() != SHA256:
        raise ValueError("generated Mermaid SHA-256 differs from pinned V8.4")
    if parse(source) != registry:
        raise ValueError("typed registry records differ from the Mermaid source")
    return source


def read_source():
    source = SOURCE.read_bytes()
    if hashlib.sha256(source).hexdigest() != SHA256:
        raise ValueError("source SHA-256 differs from pinned V8.4")
    return source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("build", "validate", "generate"))
    args = parser.parse_args()
    try:
        if args.command == "build":
            REGISTRY.write_bytes(encode(parse(read_source())))
            return
        on_disk = REGISTRY.read_bytes()
        registry = json.loads(on_disk)
        generated = generate(registry)
        if args.command == "generate":
            sys.stdout.buffer.write(generated)
            return
        if generated != read_source() or on_disk != encode(registry):
            raise ValueError("the source or registry differs from the deterministic round trip")
        print(json.dumps(registry["counts"], sort_keys=True))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
