---
name: newborn-panel-triage
description: Triage a newborn screening gene panel VCF, verify each variant against ClinVar, prioritise findings for clinician review, and state explicitly what cannot be concluded.
license: MIT
compatibility: "Network: eutils.ncbi.nlm.nih.gov (ClinVar E-utilities) in --evidence live mode only. --evidence cache and --evidence off run fully offline."
metadata:
  version: 0.1.0
  author: ClawBio Hackathon team (Sidra Medicine, Track 2 Women's and Newborn Health)
  domain: clinical-genomics
  tags: [newborn-screening, gene-panel, vcf, clinvar, triage, uncertainty, reproducibility]
  inputs: [single-sample VCF (.vcf/.vcf.gz) with GENE/HGVSc/CLNSIG INFO and PANEL_COVERAGE + SAMPLE_META headers, panel rules JSON]
  outputs: [report.md, report.html, result.json, audit_log.json, reproducibility/commands.sh, reproducibility/checksums.sha256, reproducibility/environment.yml]
  dependencies: [python>=3.10, requests (live mode only)]
  demo_data: demo/demo_newborn.vcf (synthetic; real variants at illustrative positions)
  endpoints: [https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi, https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi]
  runtime:
    alias: nbs-triage
    demo_args: --demo --evidence cache
  openclaw:
    requires:
      bins: [python3]
    trigger_keywords: [newborn screening, NBS panel, triage newborn, gene panel triage, what cannot be concluded, heel prick genetics]
---

# Newborn Panel Triage

## Trigger
Use when the user asks to triage, interpret or review a **newborn screening gene panel** (a VCF from a newborn, dried blood spot or cord blood), asks what a newborn panel shows, or asks what **cannot be concluded** from one. Also use for clinical questions about a screened newborn ("Does this baby have PKU?"). The skill answers those with an explicit `CANNOT_CONCLUDE` and the evidence behind it.

## Why This Exists
Genomic newborn screening reports usually give an answer for every gene. The dangerous failure is a report that *sounds* certain when it is not: "no variant found" in a gene that was never read, a carrier called where a second variant could be hidden, a pathogenic call resting on a mislabelled annotation. This skill triages every gene **and** writes down every question the data cannot answer, with the reason and the test that would settle it.

## Core Capabilities
1. **Input validation and sample QC:** VCF structure, reported sex, contamination, sex-consistency (heterozygous X calls in a male).
2. **Coverage check:** a gene with no variant and inadequate or unreported coverage is *not assessable*, never "negative".
3. **Variant QC:** FILTER, read depth, genotype quality, allele balance, biologically implausible genotypes.
4. **Evidence retrieval:** every variant is looked up in **NCBI ClinVar** (E-utilities esearch on `[varname]` + esummary). Records: accession, classification, review status (0–4 stars), last evaluated, conditions.
5. **Evidence validation:** the input's classification is compared with ClinVar. Results are *concordant*, *discordant* (flagged as conflicting evidence) or *unverified*. Evidence strength is graded from review stars. ClinVar conditions are checked against the panel condition.
6. **Gene triage rule engine:** six verdicts (positive genotype, phase unknown, uncertain, not assessable, carrier, no finding). Each carries the rule ID and reason.
7. **Prioritisation:** high (specialist review now), further investigation, not assessable (alternative assay), low.
8. **Uncertainty analysis:** gene-level and sample-level "cannot conclude" items, each typed (Phase unknown, Uncertain variant, Failed quality check, Low coverage, Method cannot see it, Conflicting evidence, Evidence unverified, Genotype is not phenotype, ...) with a next step.
9. **Question routing with refusal:** `--question` is classified. Diagnostic, prognostic, severity, treatment and "all clear" questions return `CANNOT_CONCLUDE` plus what *can* be said.
10. **Audit trail and reproducibility:** every step, tool, parameter and rule decision is logged. Input, rules and evidence-cache SHA-256 and a findings digest are recorded. Offline rerun reproduces the live run exactly.

## Scope
In scope: SNVs and small indels in a defined newborn panel (22 genes by default, editable rules JSON). Out of scope: diagnosis, CNV/SV calling, repeat expansions, mosaicism, phasing, ACMG classification from scratch, and parent-facing communication.

## Input Formats
- **VCF** (single sample, `.vcf` or `.vcf.gz`). INFO: `GENE` (or `SYMBOL`), `HGVSc`, `HGVSp`, `CLNSIG`, optional `GNOMAD_AF`, `NOTE`. FORMAT: `GT:DP:GQ:AD`.
- Headers: `##SAMPLE_META=<ID=…,ReportedSex=M|F,Contamination=0.004,SampleType=DBS>` and one `##PANEL_COVERAGE=<Gene=PAH,MeanDP=142,Pct20x=99.6>` per gene (e.g. from mosdepth).
- **Rules JSON**, the starter schema (`rules_version`, `min_read_depth`, `genes{condition, inheritance, source_url}`) extended with optional `confirmatory_test`, `technical_limit`, `negative_result_note`, `clinvar_condition_terms` and thresholds.

## Workflow
`plan → load_rules → validate_input → sample_qc → coverage_check → variant_qc → evidence_retrieval (ClinVar) → evidence_validation → gene_triage → prioritisation → uncertainty_analysis → [answer_question] → report`

## CLI Reference
```bash
python newborn_panel_triage.py --demo --evidence cache --output out/            # offline demo
python newborn_panel_triage.py --input baby.vcf.gz --output out/ --evidence live  # live ClinVar
python newborn_panel_triage.py --demo --question "Does this baby have PKU?"      # refusal demo
python newborn_panel_triage.py --input baby.vcf --rules my_panel.json --evidence off
```
| Flag | Default | Meaning |
|---|---|---|
| `--input` | required unless `--demo` | VCF path |
| `--output` | `nbs_triage_output` | output directory |
| `--rules` | `rules/nbs_panel_rules.json` | panel rules |
| `--evidence` | `live` | `live` (NCBI, writes cache), `cache` (offline, reproducible), `off` |
| `--cache` | `evidence_cache/clinvar_cache.json` | ClinVar response cache |
| `--question` | none | clinical question to route and answer or refuse |

## Demo
`python newborn_panel_triage.py --demo --evidence cache --output examples/demo_output` triages synthetic newborn NB-SIM-0042 (male, DBS, 15 variants, 22 genes). Expected result: 3 high priority (ABCD1, G6PD, PAH phase unknown), 4 further investigation (BTD, CFTR, GALT, IL2RG), 5 not assessable (SMN1, CYP21A2, HBA1/HBA2, IDUA, GCDH), 10 low, 3 conflicting-evidence variants, 13/15 variants verified in ClinVar.

## Algorithm / Methodology
Verdict rules in order (first match wins):
1. **R-positive_genotype**: QC-passing P/LP variant, homozygous (or hemizygous in a male for X-linked genes).
2. **R-phase_unknown**: ≥2 heterozygous QC-passing P/LP variants in an AR gene.
3. **R-uncertain**: any VUS/conflicting variant, or any non-benign variant failing QC.
4. **R-carrier**: one heterozygous P/LP variant in an AR gene.
5. **R-not_assessable**: technically limited gene, or coverage below `min_pct_target_20x` or unreported.
6. **R-no_finding**: otherwise.

The effective classification is ClinVar's when a matching record exists, otherwise the input's, which is then flagged *Evidence unverified*. Discordance raises a low-priority gene to *further investigation*.

## Example Queries
- "Triage this newborn panel and tell me what you cannot conclude."
- "Does this baby have PKU?" → `CANNOT_CONCLUDE` + PAH evidence + next test.
- "Is the baby free of genetic disorders?" → `CANNOT_CONCLUDE` (negative panel limitation).
- "Which variants are of uncertain significance?"

## Example Output
```
Newborn Panel Triage v0.1.0: sample NB-SIM-0042
  genes 22 | variants 15 (ClinVar-verified 13) | high 3 | investigate 4 | not assessable 5 | low 10 | conflicting 3 | open questions 27
```
See `examples/demo_output/report.md` and `report.html`.

## Output Structure
```
out/
  report.md            human-readable report with evidence table, cannot-conclude list, agent log, sources
  report.html          interactive clinician portal with the result embedded (evidence explorer, review workflow)
  result.json          machine-readable result (overview, genes, evidence, limits, audit, provenance)
  audit_log.json       steps (tool, params, detail, checksums) + every rule decision
  reproducibility/
    commands.sh        exact command + offline rerun command
    checksums.sha256   input, rules, evidence cache, outputs
    environment.yml
```

## Dependencies
Python ≥ 3.10 standard library; `requests` for `--evidence live` only.

## Gotchas
1. **Transcript nomenclature.** ClinVar names variants on current MANE transcripts. Legacy names (BTD c.1330G>C/D444H → c.1270G>C/p.Asp424His; G6PD Mediterranean c.563C>T → c.653C>T) will not match and are reported *unverified*, not guessed.
2. **Repeat/complex notation** (CFTR `c.1210-34TG[11]T[5]`) rarely matches ClinVar's naming and stays unverified.
3. **Coverage headers are mandatory for negatives.** Without `PANEL_COVERAGE`, every gene without a variant is *not assessable*.
4. **ClinVar changes.** Live results can differ from a cached run. Reproduce with `--evidence cache` and the committed cache SHA-256.
5. **Reported sex drives X-linked logic.** A wrong sex flips hemizygous/heterozygous interpretation; the sex-consistency check flags it but cannot fix it.

## Safety
Research tool. Not a medical device. Never states a diagnosis, prognosis, severity or treatment need. Every positive genotype says "screening result, not a diagnosis" and names the confirmatory test. Genes that could not be assessed are never reported as negative. Demo data is synthetic and labelled. No patient data leaves the machine except variant HGVS strings sent to NCBI in live mode.

## Agent Boundary
The agent may run the skill, read its outputs and explain them. It must not override verdicts, drop `cannot_conclude` items, convert `not_assessable` to negative, or answer a diagnostic question that the skill refused. Final sign-off is a human specialist's (Human review block in the report and portal).

## Integration with Bio Orchestrator
Route newborn-panel VCFs and newborn screening questions here. No other skill in the ClawBio catalogue (111 skills, checked 2026-12-05) covers newborn screening. Upstream: `nfcore-sarek-wrapper` (FASTQ → VCF), `variant-annotation`. Pair with `sample-qc-triage` (sex/contamination upstream), `vcf-annotator` (to produce GENE/HGVSc/CLNSIG), `cnv-acmg-classifier` (for SMN1/HBA/CYP21A2 copy number) and `pharmgx-reporter` (medication safety; MT-RNR1/G6PD are newborn-relevant).

## Maintenance
Update `rules/nbs_panel_rules.json` (bump `rules_version`) as panels change. Refresh the evidence cache with `--evidence live` and commit it with its SHA-256. Re-run `python -m unittest discover -s tests`.

## Citations
- Landrum MJ et al. ClinVar: improvements to accessing data. *Nucleic Acids Res.* 2020;48(D1):D835–D844.
- NCBI E-utilities: https://www.ncbi.nlm.nih.gov/books/NBK25501/
- Richards S et al. Standards and guidelines for the interpretation of sequence variants (ACMG/AMP). *Genet Med.* 2015;17(5):405–424.
- MedlinePlus Genetics gene pages (links in the rules file); GeneReviews links from the starter rules file.
