# Architecture Registry V8.4

[MASTER-V8.4.txt](MASTER-V8.4.txt) is the authoritative Mermaid source for
ARCHITECTURE-REGISTRY-V8.4. Its SHA-256 is
`1cc7704152f6f1e3c91f9b36e19fe22202185aa56cac7232d364bccd0ee050bd`.

[registry.json](registry.json) contains an ordered statement list with line
numbers and parent subgraph paths. Typed records expose node IDs, labels and
shapes, individual edge endpoints, operators and labels, subgraph boundaries,
and class definitions and assignments. Each record also preserves the exact
source line, including comments, blank lines and line endings. The generator
cross-checks the typed records and the pinned hash before writing Mermaid.

Run from the repository root with Python 3.12.

```sh
python docs/architecture-registry/v8.4/registry.py build
python docs/architecture-registry/v8.4/registry.py validate
python -m unittest discover -s docs/architecture-registry/v8.4
python docs/architecture-registry/v8.4/registry.py generate > /tmp/MASTER-V8.4.mmd
cmp docs/architecture-registry/v8.4/MASTER-V8.4.txt /tmp/MASTER-V8.4.mmd
```
