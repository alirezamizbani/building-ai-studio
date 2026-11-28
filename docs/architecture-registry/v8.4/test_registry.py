"""Structural and byte-fidelity tests for the V8.4 registry."""

import json
import unittest

from registry import REGISTRY, encode, generate, parse, read_source


class RegistryTests(unittest.TestCase):
    def test_source_and_registry_round_trip(self):
        source = read_source()
        committed = REGISTRY.read_bytes()
        registry = json.loads(committed)
        self.assertEqual(encode(parse(source)), committed)
        self.assertEqual(generate(registry), source)
        self.assertEqual(parse(generate(registry)), registry)

    def test_inventory_and_labelled_edges(self):
        registry = parse(read_source())
        self.assertEqual(
            registry["counts"],
            {"nodes": 491, "edges": 667, "subgraphs": 57,
             "class_definitions": 5, "class_assignments": 12},
        )
        statements = registry["statements"]
        module_ids = {item["id"] for item in statements if item["kind"] == "subgraph"
                      and not item["scope"] and item["id"] in {f"M{i:02}" for i in range(1, 11)}}
        self.assertEqual(len(module_ids), 10)
        self.assertIn(
            {"source": "L6", "target": "L3", "operator": "-.->", "label": "Measured weaknesses"},
            [link for item in statements if item["kind"] == "edges" for link in item["links"]],
        )

    def test_structural_errors(self):
        for old, new, message in (
            (b"flowchart TB", b"flowchart TB\nend", "unexpected subgraph end"),
            (b"L0 --> L1", b"L0 --> MISSING_ID", "undefined diagram ID"),
            (b"flowchart TB", b"flowchart TB\nsubgraph OPEN[\"Open\"]", "unclosed subgraphs"),
            (b"flowchart TB", b"flowchart TB\nL0[\"Duplicate\"]", "duplicate diagram ID"),
            (b"classDef existing", b"classDef unused", "undefined class"),
        ):
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                parse(read_source().replace(old, new, 1))

    def test_tampered_registry(self):
        registry = parse(read_source())
        node = next(item for item in registry["statements"] if item["kind"] == "node")
        node["label"] = "Tampered label"
        with self.assertRaisesRegex(ValueError, "typed registry records"):
            generate(registry)
        node["raw"] = node["raw"].replace("L0", "LX", 1)
        with self.assertRaisesRegex(ValueError, "generated Mermaid SHA-256"):
            generate(registry)


if __name__ == "__main__":
    unittest.main()
