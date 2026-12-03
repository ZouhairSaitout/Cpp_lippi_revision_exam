# libontology with reasonable: what changed, how to run it, analysis prompt

## What's in the delivery

- `libontology-reasonable.patch`: the changes, against the public repo (Orange-OpenSource/dseco, commit `7d45db2`, libontology 1.1.0).
- `libontology/`: the full `tools/libontology` folder with the changes already applied (in case the patch doesn't apply).
- `example_report_public_data/`: the inventory on the public test data, so you can see what the report looks like.

### What changed in libontology (1.1.0 → 1.2.0)

RDFLib stays. Only the inference changes:

- New `ontology_reasoning.py`: class `OntologyReasoner`. `materialize(graph)` runs reasonable on the rdflib graph, then our patch rules (SPARQL UPDATE), and repeats until nothing new is added.
  - reasonable's output is added as it is. Nothing is filtered, with one exception: reasonable gives back every plain literal `"42"` as `"42"^^xsd:string`. In RDF 1.1 these are the same literal, but rdflib sees two, so every string triple would be in the graph twice. `libontology-query` then printed duplicated rows (that's how `test_query` caught it). The copy is skipped only when the plain version is already there (`is_plain_string_copy`). Delete those 3 lines if you want reasonable's raw output.
- `libontology-update`, `-bulk_update`, `-query`, `-ask` and `-describe` call `OntologyReasoner().materialize(self.graph)` where they called owlrl before. Nothing else changed in these files.
- `libontology-infer --reasoner reasonable` is new. `owlrl`, `pellet` and `hermit` are still there.
- New `libontology-inference-diff`: the inventory tool (see below).
- `libontology/rules/`: 17 patch rules, one OWL 2 RL rule per `.sparql` file, with the license header and an if/then comment.
  - Instance level: `prp-spo2` (property chains of 2 and 3 properties) and `cls-oo`.
  - Schema level: `scm-dom1/2`, `scm-rng1/2`, `scm-spo`, `scm-eqc2`, `scm-eqp1/2`, `scm-hv`, `scm-svf1/2`, `scm-avf1/2`, `scm-int`, `scm-uni`.
- `libontology/rules/optional/`: **not loaded**. These are the rules that only produce "noise" (`scm-cls`: `C subClassOf C`, `C subClassOf owl:Thing`…; `scm-op-dp`: `p subPropertyOf p`…; `prp-key`: only sameAs). Move a file to `rules/` to turn it on. That's a decision for you and your tutor.
- Tests: `test_ontology_reasoning.py` (one test per OWL construct used in DSecO) and `test_ontology_owl2rl_rules.py` (every OWL 2 RL rule, reasonable + rules vs owlrl). The 5 rules not covered are listed explicitly in `NOT_COVERED`.
- `pyproject.toml` (`reasonable==0.4.4`, package data `rules/*.sparql`, new command), `uv.lock`, `README.md` and `CHANGELOG.md` are updated.

### OWL 2 RL coverage (checked rule by rule, in `test_ontology_owl2rl_rules.py`)

| | reasonable alone | reasonable + our rules | owlrl |
|---|---|---|---|
| instance rules (prp-*, cax-*, cls-*, eq-*) | all except prp-spo2, prp-key, cls-oo, eq-ref | all except prp-key, eq-ref | all |
| schema rules (scm-*) | only scm-sco, scm-eqc1 | all except scm-cls, scm-op/dp | all |

Not covered, on purpose (in `rules/optional/`): `eq-ref` (x sameAs x), `scm-cls`, `scm-op/dp` (reflexive / owl:Thing triples), `prp-key` (DSecO has no owl:hasKey). Not covered at all: owlrl's datatype axioms (`"1"^^xsd:integer a xsd:decimal`, `xsd:integer a rdfs:Datatype`…), which are not OWL 2 RL rules on data.

### Tests (36: the 20 old ones + 16 new)

31 pass. The failures:

| test | result | why |
|---|---|---|
| `test_infer_pellet` | ERROR | Pellet (Java) crashes in my environment. It **fails the same way on the unmodified version**, so it isn't caused by this change. Check it on your machine. |
| `test_update` | FAIL | The expected file `test_onto_updated.ttl` was produced by owlrl: it holds 64 `owl:sameAs` and owlrl's schema triples. The data part is the same. |
| `test_describe` | FAIL | The expected RDF/XML has `Didier owl:sameAs Didier` (owlrl's eq-ref). |
| `test_stats` | FAIL | The expected counts come from owlrl's closure (134 triples vs 16): sameAs, `xsd:integer a rdfs:Datatype`… |
| `test_smart_diff` | FAIL | Same reason as `test_stats` (it uses the stats). |

I didn't change any expected file or any reasoner output to make these pass. You'll decide with your tutor.

### Speed, on the public test data (×10, 5.8k triples, 8 update queries, `--infer-each`)

| | owlrl | reasonable + rules |
|---|---|---|
| inference (8 times) | 13.3 s | 2.2 s (1.6 reasonable + 0.6 patch rules) |
| update queries (rdflib SPARQL) | 28.9 s | 28.4 s |
| total `bulk_update` | 43 s | 32 s |

Inference is about 6× faster. But on this data, two update queries (`080_insert_has_multi_AS`, `090_…different_orgu`) take 28 s in rdflib's SPARQL engine, and that part doesn't change. Your timings on the internal graph will show what the split is there.

---

## Step by step (you run these, not the model)

```bash
# 0. Does the internal libontology match the public one?
cd <internal repo>
git checkout -b reasonable
git apply --check /path/to/libontology-reasonable.patch && echo "OK: same files, the patch applies"
# if it doesn't apply, see what differs:
git clone https://github.com/Orange-OpenSource/dseco /tmp/dseco-public
git -C /tmp/dseco-public checkout 7d45db2
diff -rq tools/libontology /tmp/dseco-public/tools/libontology -x .venv -x '*.egg-info' -x __pycache__

# 1. Apply
git apply /path/to/libontology-reasonable.patch
cd tools/libontology && uv sync

# 2. Old version, for comparison: a worktree on the branch without the patch
git worktree add ../../libonto-old main
(cd ../../libonto-old/tools/libontology && uv sync)

KG=/path/to/test_ontology.ttl      # the internal graph, already inferred once
Q=/path/to/queries_update          # the update queries

# 3. Bulk update, old vs new (your terminal gives the times)
(cd ../../libonto-old/tools/libontology && uv run libontology-bulk_update --ontology $KG --queries-dir $Q --infer-each --destination /tmp/out_owlrl.ttl)
uv run libontology-bulk_update --ontology $KG --queries-dir $Q --infer-each --destination /tmp/out_reasonable.ttl

# 4. A single inference, same input, both reasoners (both are in the new version)
uv run libontology-infer --ontology $KG --reasoner owlrl      --destination /tmp/infer_owlrl.ttl
uv run libontology-infer --ontology $KG --reasoner reasonable --destination /tmp/infer_reasonable.ttl

# 5. The inventories
uv run libontology-inference-diff --left /tmp/out_owlrl.ttl   --right /tmp/out_reasonable.ttl   --base $KG --destination inventory_bulk
uv run libontology-inference-diff --left /tmp/infer_owlrl.ttl --right /tmp/infer_reasonable.ttl --base $KG --destination inventory_infer

# 6. Tests
uv run python -m unittest discover -s tests 2>&1 | tee tests_result.txt
```

Note: `libontology-infer` goes through RDF/XML, which can't write a literal as a subject. So "literal as subject" only shows up in `inventory_bulk`.

---

## Prompt for MiniMax / Qwen (analysis only)

Start the model in `tools/libontology`, after steps 0–6, and paste this:

```
You are analysing results that are ALREADY computed. Your only job is to read them and write one document.

STRICT RULES
- Do NOT run libontology-* commands, update queries, reasoners or tests. Do NOT modify any file.
  The only file you create is docs/inference_inventory.md.
- Read inventory_bulk/report.md and inventory_infer/report.md COMPLETELY, from the first line to the last.
- Every number you write must come from report.md or from a command over the WHOLE TSV file, for example:
    awk -F'\t' 'NR>1 {print $1}' inventory_bulk/only_in_owlrl.tsv | sort | uniq -c | sort -rn
    awk -F'\t' 'NR>1 && $1 ~ /data/ {print $1" | "$2}' inventory_bulk/only_in_reasonable.tsv | sort | uniq -c
  Never estimate from the examples. Never stop after a few lines of a file.
- Every category of the "Overview by category" tables must be in your document, including those
  with 0 differences (write "identical").
- Don't decide anything: describe, measure, and list the questions. The maintainers decide.

INPUTS
- inventory_bulk/: owlrl vs reasonable after the full bulk update (--infer-each)
- inventory_infer/: owlrl vs reasonable after one inference on the same input
  Each folder has report.md, only_in_owlrl.tsv, only_in_reasonable.tsv (columns: category, detail,
  subject, predicate, object) and in_both.tsv.
- tests_result.txt: output of the test suite
- libontology/rules/ and libontology/rules/optional/: our patch rules (each file says which OWL 2 RL rule it is)
- the SPARQL queries of the project: search the repository for *.sparql and *.rq files
  (queries/, queries_update/, conformity queries)

WHAT EACH CATEGORY USUALLY COMES FROM (check it against the examples; don't assume)
- "owl:sameAs, reflexive": owlrl rule eq-ref (every resource sameAs itself). Not loaded on purpose.
- "owl:sameAs, between two different nodes": prp-fp / prp-ifp / prp-key on functional properties. Look at the examples.
- "literal as subject": owlrl datatype axioms ("1"^^xsd:integer a xsd:decimal). Not an OWL 2 RL data rule.
- "built-in vocabulary": owlrl axiomatic triples (xsd:integer a rdfs:Datatype, rdfs:label a owl:AnnotationProperty,
  xsd datatype disjointness).
- "rdf:type owl:Thing" only in reasonable: reasonable types every resource as owl:Thing.
- "schema, reflexive" and "subClassOf / domain / range owl:Thing": owlrl scm-cls / scm-op / scm-dp
  (in rules/optional/, not loaded).
- "data, rdf:type of individuals" and "data, property values": THE MOST IMPORTANT. Any difference here
  changes query results.

WRITE docs/inference_inventory.md WITH:
1. Summary: the Sizes and Overview tables of both reports, copied exactly.
2. Data differences (data, rdf:type of individuals / data, property values): if not zero, every predicate
   and class with its count and 3 examples; look in the ontology (TBox) for the axiom that explains it
   (chain, inverse, domain/range, union...). If zero, say so clearly.
3. One section per other category: what it is in simple words, 3 examples, count (bulk and infer),
   where it comes from (rule or mechanism, checked against the examples).
   Impact on our queries: grep every .sparql/.rq file of the repo for the predicate/class
   (owl:sameAs, owl:Thing, rdfs:subClassOf, rdfs:Datatype...) and for generic patterns
   (?x a ?type, ?s ?p ?o, COUNT). Give the file names that could change. Write
   "no query uses it" only if the grep finds nothing.
4. Blank nodes: section 5 of the reports (counts, categories, examples). Remember that the TSV writes
   blank nodes with stable names, so the same name in both files means the same blank node.
5. Literal forms: section 4 of the reports.
6. Every predicate and every class with a non-zero difference (sections 6 and 7), as a table.
7. Tests: every FAIL/ERROR of tests_result.txt with the reason (read the test and its expected file;
   say if the expected file was produced by owlrl). Don't fix anything.
8. Questions for the maintainers: one line per choice to make, e.g. "keep rdf:type owl:Thing on every
   resource?", "load rules/optional/scm-cls.sparql?", "regenerate the expected test files with reasonable?".
```
