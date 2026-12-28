"""Build DSecO with the modules you choose.

Usage: python3 mix.py cveo httpo
"""
import sys
from pathlib import Path

from rdflib import OWL, RDF, Graph, URIRef

ROOT = Path(__file__).resolve().parent

modules = ["dseco"] + sorted(set(sys.argv[1:]) - {"dseco"})
name = "-".join(modules)
files = {m: ROOT / m / f"{m}.ttl" for m in modules}

missing = [m for m in modules if not files[m].exists()]
if missing:
    sys.exit(f"Module not found: {', '.join(missing)}")

out = ROOT / "mix" / name
out.mkdir(parents=True, exist_ok=True)

mix = URIRef(f"https://w3id.org/dseco/mix/{name}")
imports = Graph()   # only the owl:imports, for Protege
merged = Graph()    # everything in one file, for rdflib
catalog = []

for m in modules:
    try:
        g = Graph().parse(files[m])
    except Exception as error:
        sys.exit(f"Error in {files[m]}\n{error}")
    iri = next(g.subjects(RDF.type, OWL.Ontology))   # the ontology IRI, no version
    imports.add((mix, OWL.imports, iri))
    catalog.append(f'    <uri id="{m}" uri="../../{m}/{m}.ttl" name="{iri}"/>')
    for header in list(g.subjects(RDF.type, OWL.Ontology)):
        g.remove((header, None, None))   # one file = one ontology header
    for prefix, uri in g.namespaces():
        if prefix:
            merged.bind(prefix, uri)
    merged += g

imports.add((mix, RDF.type, OWL.Ontology))
merged.add((mix, RDF.type, OWL.Ontology))

imports.serialize(out / f"{name}.ttl")
merged.serialize(out / f"{name}-merged.ttl")
(out / "catalog-v001.xml").write_text(
    '<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n'
    '<catalog xmlns="urn:oasis:names:tc:entity:xmlns:xml:catalog" prefer="public">\n'
    + "\n".join(catalog) + "\n</catalog>\n"
)
print(f"mix/{name}/ is ready")
