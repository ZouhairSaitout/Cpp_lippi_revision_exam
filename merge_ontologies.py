"""Merge dseco.ttl + companion modules into one file for the build/inference step.

Owlready2 (pellet/hermit in libontology) follows owl:imports and tries to download
them; the w3id IRIs of the new modules are not published yet. So we merge the files
ourselves and drop the owl:imports triples from the merged copy.

Usage: uv run merge_ontologies.py --destination merged.ttl dseco.ttl cve.ttl httpo.ttl
"""

import argparse

from rdflib import Graph
from rdflib.namespace import OWL


def merge(files, destination):
    g = Graph()
    for f in files:
        g.parse(f, format="turtle")
    g.remove((None, OWL.imports, None))
    g.serialize(destination=destination, format="turtle")
    return len(g)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", help="ontology files, dseco.ttl first")
    parser.add_argument("--destination", required=True, help="merged ttl file")
    args = parser.parse_args()
    print(f"{merge(args.files, args.destination)} triples -> {args.destination}")
