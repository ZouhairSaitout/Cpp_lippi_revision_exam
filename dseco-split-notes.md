# DSecO split: CVE and HTTPO modules — notes

Based on the public repo (Orange-OpenSource/dseco), now at v2.0.0. The internal repo may differ, so check these findings against it.

Drafted: `cve.ttl`, `httpo.ttl` and a DNS-only `dseco.ttl` (as a diff, `dseco-dns-only.diff`). Tested on a small graph with both owlrl and reasonable. The full builder was not run.

## What the repo showed

- **9 terms are used but never declared.** The mappings write `LAYER`, `affects`, `hasScore`, `hasSeverity`, `hasVector`, `hasRecommendation`, `hasAdvisory`, `hasPath` and `hasOwner`, but `dseco.ttl` doesn't define any of them. `cve.ttl` now declares all of them except `hasOwner`. That one comes from janus (the DNS collector), so it stays in dseco, and someone needs to say what it means.
- **`:TAG` was deleted but is still listed** in the disjoint classes. The diff removes it.
- **SERVICEID stays in dseco.** The janus and carto mappings also write `hasServiceId`. Its domain was removed: two `rdfs:domain` statements mean the intersection, not the union, so a second one in `cve.ttl` wouldn't work.
- **Nothing linked a CVE to an FQDN.** `isIncludedIn` is now transitive, and an inferred `cve:isExposedTo` was added. It catches a CVE on the image hosting the FQDN, or on anything inside it (layer → package).
- **reasonable skips property chains.** It handles inverses and transitivity, but not `owl:propertyChainAxiom`. That includes the existing `hasAS` and `isCNAMEOfCNAMEOf`, which matters for the owlrl vs reasonable comparison. `prp_spo2.sparql` is a generic fix: with it, reasonable gives the same results as owlrl.

## What's next after the move

1. **Add a merge step.** `builder.sh` only reads `../dseco.ttl`. Owlready2 (behind pellet) follows `owl:imports` and would try to download the new modules' IRIs, which aren't published. `merge_ontologies.py` merges the files and drops the imports before step 2.
2. **Pick a namespace with the tutor.** The drafts use their own namespaces (`cve:`, `httpo:`), which means editing about 20 mappings and queries. Keeping the `dseco:` IRIs means no edits, but then the files are only split, not truly separate ontologies.
3. **Move the SBOM queries and tests with the module,** and add a test query for "FQDNs exposed to a CVE with a score ≥ 9".
4. **Link to existing vocabularies loosely.** UCO has no vulnerability class (checked in its current repo), so the draft points to SPDX 3 with `skos:closeMatch`. A real equivalence isn't possible: in SPDX, `affects`, `contains` and `dependsOn` are values of a relationship type, not properties, and SPDX limits the `affects` type to `VexAffectedVulnAssessmentRelationship` relationships ([SPDX 3.0.1 RelationshipType](https://spdx.github.io/spdx-spec/v3.0.1/model/Core/Vocabularies/RelationshipType)).

## HTTPO suggestions

- **Model an ENDPOINT (FQDN + scheme + port), not booleans on the FQDN.** `answersOnPort443 = true` loses which IP answered, the status code and the certificate. There's also a hidden bug: `answersOnPort` is functional, so one FQDN with 443 = true and 80 = false would make the graph inconsistent. In the draft, the reasoner classifies each endpoint as HTTPS or HTTP from its scheme. That worked with both reasoners.
- **Enable more httpx output.** Turn on `-tls-grab`, `-location` and `-td`. `-td` reports detected technologies using the Wappalyzer dataset, and `-tls-grab` collects TLS/SSL data from the server ([httpx README](https://github.com/projectdiscovery/httpx)).
- **Write the use cases that link DNS and HTTP first**, then add only the terms they need:
  - HTTP that doesn't redirect to HTTPS
  - certificates expiring soon, or whose SAN doesn't cover the FQDN
  - the IP that answered differs from what DNS currently resolves, or is outside our subnets
  - subdomain takeover: a CNAME to a cloud resource that answers 404 (extends `uc_domain_hijacking`)
  - later, detected technology → CVE, to get exposure for services that have no SBOM
- **Link to the W3C HTTP vocabulary only with `closeMatch`.** It's not a standard: W3C published it as a Working Group Note because the working group's charter ended ([HTTP Vocabulary in RDF 1.0](https://www.w3.org/TR/HTTP-in-RDF10/)).

## Files

- `cve.ttl`
- `httpo.ttl`
- `dseco-dns-only.diff`
- `prp_spo2.sparql`
- `merge_ontologies.py`
