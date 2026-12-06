# Newborn Panel Triage: a ClawBio skill

**Track 2, Women's and Newborn Health.** *Triage a newborn screening gene panel, and state what cannot be concluded.*

Every finding is explainable, every conclusion is traceable, and every uncertainty is visible.

> ClawBio is a research tool. Not a medical device. All demo data is synthetic.

## Quickstart (2 minutes, offline)
```bash
cd newborn-panel-triage
python newborn_panel_triage.py --demo --evidence cache --output out
# open out/report.html in a browser (the clinician portal, data embedded)

python newborn_panel_triage.py --demo --evidence cache --output out_q --question "Does this baby have PKU?"
python -m unittest discover -s tests -v          # 14 tests
```
Live evidence: `--evidence live` queries NCBI ClinVar and refreshes the cache. Cache and off modes use only the Python standard library; live mode needs `pip install requests`.

## The three starter questions

**1. What problem does this solve, and for whom?**
Genomic newborn screening reports give an answer for every gene, and the dangerous failures are silent:
- a gene that was never read is reported as "no variant";
- a carrier is called where a second variant could be hidden;
- a pathogenic call rests on a wrong annotation.

The users are newborn screening lab scientists and the paediatricians and genetic counsellors who act on the result. They get a prioritised review worklist with the evidence for each finding. They also get an explicit list of what the sample **cannot** tell them, and which test would.

**2. What tools and databases already exist?**
None of the 111 skills on https://clawbio.ai/skills (checked 5 Dec 2026) covers newborn screening. This skill is built to sit between existing skills, not duplicate them:

| ClawBio skill | Relationship |
|---|---|
| `nfcore-sarek-wrapper` | upstream: FASTQ → VCF |
| `vcf-annotator` / `variant-annotation` | upstream: adds GENE, HGVSc, ClinVar significance to the VCF |
| `sample-qc-triage` | upstream: identity, sex, contamination |
| `cnv-acmg-classifier` | downstream: copy-number genes this skill flags as not assessable (SMN1, HBA1/HBA2, CYP21A2) |
| `clinical-variant-prioritizer`, `clinical-variant-reporter` | neighbours: adult / ACMG classification. Not newborn-specific, no inheritance-aware triage, no "cannot conclude" list |
| `prs-abstain`, `prs-applicability-gate` | same principle (withhold an unsupported answer), applied to risk scores |

Databases: NCBI ClinVar (live E-utilities, cached for reproducibility), MedlinePlus Genetics, GeneReviews.

**3. What files go in, and what comes out?**
- **In:** a single-sample VCF (`.vcf` or `.vcf.gz`) with GENE/HGVSc/CLNSIG INFO fields, a `SAMPLE_META` header and per-gene `PANEL_COVERAGE` headers, plus `rules/nbs_panel_rules.json` (panel genes, thresholds, confirmatory tests).
- **Out:** `report.html` (clinician portal), `report.md`, `result.json`, `audit_log.json`, and `reproducibility/` (`commands.sh`, `checksums.sha256`, `environment.yml`).

```
nfcore-sarek-wrapper → vcf-annotator → sample-qc-triage → [newborn-panel-triage] → cnv-acmg-classifier + confirmatory tests + specialist sign-off
```

## How the hackathon brief maps to this skill
| Brief component | Where it lives |
|---|---|
| Data input (synthetic) | `demo/demo_newborn.vcf`: VCF with sample metadata and per-gene coverage; any VCF via `--input` |
| AI agent: interprets the question, picks the workflow | `plan()`: intent routing, logged as step 1. An LLM agent (Claude/OpenClaw) reads `SKILL.md` to decide when to call the skill |
| ClawBio skill | `SKILL.md` (full template) + `newborn_panel_triage.py` + `tests/` + `demo/` |
| Analysis engine | sample QC → coverage → variant QC → 6 verdict rules → prioritisation |
| Evidence validation | live ClinVar lookup per variant; concordant / discordant / unverified; review stars → strength; condition match |
| Decision support | priority: high / further investigation / not assessable / low, with actionability text |
| Uncertainty management | every gene lists `cannot_conclude` items (type, what, why, next step), plus sample-level and standing limits |
| Explainability | every gene carries `Rule R-x: reason`; every variant carries the evidence reasoning |
| Audit trail | `audit_log.json`: steps (tool, parameters, checksums) + one decision per gene |
| Output interface | `report.html` portal and `report.md` |
| Reproducibility | SHA-256 of input, rules and evidence cache; findings digest; `reproducibility/commands.sh` reruns offline with an identical digest |

## Portal modules (`report.html`)
Screening overview indicators · Ask-the-agent box (with refusals) · Triage dashboard by priority · Gene detail: actionability, verdict reason, can / cannot conclude · Evidence explorer: ClinVar accession link, classification, review stars, concordance, conditions · Uncertainty dashboard and register · Agent activity log and rule decisions · Reproducibility panel · Human review: approve / amend / reject each finding, reviewer sign-off, copyable signed report.

## What the agent refuses to conclude
Asked *"Does this baby have PKU?"*, *"Is the baby free of genetic disorders?"*, *"How severe…"*, *"Does it need treatment…"*, the skill returns `CANNOT_CONCLUDE`, the matched limitation, what the data *does* show, and the confirmatory test. It never reports an unassessed gene (SMN1, CYP21A2, alpha-globin, low coverage) as negative.

## Demo result (synthetic newborn NB-SIM-0042)
- 22 genes, 15 variants, **13/15 verified in ClinVar**
- **High priority 3:** ABCD1 (hemizygous pathogenic), G6PD (hemizygous), PAH (two variants, phase unknown)
- **Further investigation 4:** BTD, GALT (ClinVar shows conflicting classifications), CFTR (5T allele unverified), IL2RG (VUS; heterozygous X call in a male → sex/identity check)
- **Not assessable 5:** SMN1, CYP21A2, HBA1/HBA2 (method cannot see them), IDUA, GCDH (low coverage)
- **Evidence correction:** the input labelled ABCD1 c.1202G>A as *VUS*; ClinVar (VCV000011300) says *Pathogenic*, so the agent raised it to high priority and recorded the conflict.

## Honest limitations
- The planner is rule-based (transparent and testable). The LLM layer is the ClawBio/OpenClaw agent that reads `SKILL.md`.
- The demo VCF places real ClinVar variants at illustrative positions. The IL2RG variant is invented.
- GeneReviews links come from the starter rules file. They sit behind a CAPTCHA and could not be machine-checked. The MedlinePlus links were checked (HTTP 200).
- No CNV, phasing, repeat expansions or mosaicism. Those are listed as *cannot conclude* items with the right follow-up test.
