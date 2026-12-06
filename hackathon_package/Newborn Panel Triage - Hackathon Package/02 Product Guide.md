# Newborn Panel Triage – Product Guide

5 December 2026

## What the product is

Newborn Panel Triage is a ClawBio skill. It triages a newborn screening gene panel, checks every variant against NCBI ClinVar, and states what cannot be concluded. It answers ClawBio Hackathon Track 2 (Women's and newborn health): *Triage a newborn screening gene panel, and state what cannot be concluded.*

The output is a prioritised review worklist for specialists, not a diagnosis. Every finding carries its evidence. Every gene lists the questions the data cannot answer, why, and the test that would answer them.

**Tagline:** Every finding explainable. Every conclusion traceable. Every uncertainty visible.

**Disclaimer, shown on every output:** ClawBio is a research tool. Not a medical device. All demo data is synthetic.

**Where everything is**

| Item | Location |
| --- | --- |
| Skill folder | `04 newborn-panel-triage skill/` in this package |
| Clinician portal (demo) | `03 Clinician Portal.html` in this package; online: [Newborn Panel Triage – Clinician Portal](https://claude.ai/artifact/8R7HSiVqWPema1F7adRmr9) |
| Pitch deck | `01 Pitch Deck.pdf` in this package; online: [Newborn Panel Triage – Hackathon Pitch](https://claude.ai/artifact/HW8rrwXPD3ihXq5TCoHsGF) |
| Skill definition | `SKILL.md` (ClawBio template, all sections) |
| Quickstart and brief mapping | `README.md` |
| Demo script (short form) | `DEMO_SCRIPT.md` |

## The three starter questions

### Problem and users

Genomic newborn screening reports give an answer for every gene, and the dangerous failures are silent:

- A gene that was never read, or that the method cannot see, is reported as "no variant".
- A carrier is called where a second variant could be hidden, or two variants are found but nobody knows if they are on the same copy.
- A pathogenic or "uncertain" label is copied from an annotation file and never checked against the evidence.

The users are newborn screening lab scientists, paediatricians and genetic counsellors. They get a review worklist with evidence, plus an explicit list of what the sample cannot tell them and which test would.

### Existing tools and databases

None of the 111 skills on [clawbio.ai/skills](https://clawbio.ai/skills) covered newborn screening when checked on 5 Dec 2026. The skill is built to sit between existing skills, not duplicate them.

| ClawBio skill | Relationship |
| --- | --- |
| `nfcore-sarek-wrapper` | Upstream: sequencing reads to VCF |
| `vcf-annotator` / `variant-annotation` | Upstream: adds gene, HGVS name and ClinVar significance |
| `sample-qc-triage` | Upstream: identity, sex, contamination |
| `cnv-acmg-classifier` | Downstream: copy-number genes flagged as not assessable (SMN1, HBA1/HBA2, CYP21A2) |
| `clinical-variant-prioritizer`, `clinical-variant-reporter` | Neighbours: adult/ACMG classification, not newborn-specific, no "cannot conclude" list |
| `prs-abstain`, `prs-applicability-gate` | Same principle (withhold an unsupported answer), applied to risk scores |

Databases: NCBI ClinVar (live E-utilities, cached for reproducibility), MedlinePlus Genetics, GeneReviews.

### Files in and out

| Direction | File | Contents |
| --- | --- | --- |
| In | `*.vcf` / `*.vcf.gz` | Single sample; INFO `GENE`, `HGVSc`, `HGVSp`, `CLNSIG`; header `SAMPLE_META` (sex, contamination, sample type) and one `PANEL_COVERAGE` line per gene |
| In | `rules/nbs_panel_rules.json` | 22-gene panel: condition, inheritance, confirmatory test, ClinVar condition terms, QC thresholds, technical limits |
| Out | `report.html` | Clinician portal with the result embedded |
| Out | `report.md` | Printable report with evidence links and agent log |
| Out | `result.json` | Machine-readable findings |
| Out | `audit_log.json` | Steps (tool, parameters, checksums) and one rule decision per gene |
| Out | `reproducibility/` | `commands.sh`, `checksums.sha256`, `environment.yml` |

## How the agent works

The agent runs eleven logged steps (triage and prioritisation are logged separately), then answers or refuses the question if one was asked. Each step is written to `audit_log.json` with its tool, parameters and detail.

1. **Plan:** classify the question's intent (diagnosis, all-clear, development, severity, treatment, uncertain variants) and pick the workflow. Diagnostic-type intents are marked for refusal up front.
2. **Load rules:** read the panel JSON and record its version and SHA-256.
3. **Validate input:** parse the VCF, sample metadata and coverage headers; record the input SHA-256.
4. **Sample QC:** reported sex, contamination (max 2%), and a sex-consistency check (a heterozygous X call in a male is flagged).
5. **Coverage check:** a gene below 95% of targets at 20x, or with no coverage line, is not assessable.
6. **Variant QC:** FILTER, depth (min 20), genotype quality (min 30), allele balance (0.25 to 0.75).
7. **Evidence retrieval:** look up each variant in ClinVar by gene and HGVS name; record accession, classification, review stars, last-evaluated date and conditions.
8. **Evidence validation:** compare the input label with ClinVar: concordant, discordant or unverified. Grade strength from review stars and check the ClinVar conditions match the panel condition.
9. **Gene triage and prioritisation:** apply the verdict rules below, first match wins.
10. **Uncertainty analysis:** write every "cannot conclude" item with its type, reason and next step.

| Rule | When it fires | Verdict | Priority |
| --- | --- | --- | --- |
| R-positive_genotype | QC-passing pathogenic variant, homozygous, or hemizygous in a male for X-linked genes | Positive genotype | High |
| R-phase_unknown | Two or more heterozygous pathogenic variants in a recessive gene | Phase unknown | High |
| R-uncertain | Any VUS or conflicting variant, or a non-benign variant failing QC | Uncertain | Further investigation |
| R-carrier | One heterozygous pathogenic variant in a recessive gene | Carrier | Low |
| R-not_assessable | Technically limited gene, or coverage too low or unreported | Not assessable | Not assessable |
| R-no_finding | None of the above | No finding | Low |

The effective classification is ClinVar's when a matching record exists, otherwise the input's, which is then flagged *Evidence unverified*. A discordance raises a low-priority gene to further investigation.

## Running it

The offline demo needs only Python 3.10 or later and runs in about two seconds. Run every command from the `newborn-panel-triage` folder.

| Task | Command |
| --- | --- |
| Offline demo (cached ClinVar evidence) | `python newborn_panel_triage.py --demo --evidence cache --output out` |
| Live ClinVar evidence (needs internet and `pip install requests`) | `python newborn_panel_triage.py --demo --evidence live --output out` |
| Refusal demo | `python newborn_panel_triage.py --demo --evidence cache --output out_q --question "Does this baby have PKU?"` |
| Your own VCF | `python newborn_panel_triage.py --input baby.vcf --output out` |
| Tests (14) | `python -m unittest discover -s tests -v` |

The terminal prints one summary line, for example: `genes 22 | variants 15 (ClinVar-verified 13) | high 3 | investigate 4 | not assessable 5 | low 10 | conflicting 3 | open questions 27`. Open `out/report.html` in a browser for the portal.

**Evidence modes:** `live` queries NCBI and refreshes the cache; `cache` replays the saved responses for an offline, identical result; `off` skips ClinVar and marks every variant unverified. Live mode sends only gene and HGVS strings to NCBI, never sample identifiers.

## Reading the clinician portal

The portal (`report.html`) reads top to bottom in the order a reviewer works: context, summary, findings, limits, audit, sign-off. It also loads any other run's `result.json` through **Load result.json**.

| Module | What it shows | How to read it |
| --- | --- | --- |
| The brief | The three starter questions answered, and where the skill sits among ClawBio skills | Context for a first-time reader |
| Screening overview | Headline, sample details, input checksum, rules version, evidence mode, and the indicator table | "Confirmed clinical diagnoses: Not established" is always shown: this is screening only |
| Ask the agent | A question box with preset questions | Diagnostic, all-clear, severity, treatment and outcome questions return **CANNOT CONCLUDE** with the matched limit, what the data does show, and the next test |
| Triage dashboard | All genes grouped by priority, with a filter per priority | Red = high priority, solid amber = further investigation, hatched amber = not assessable, slate = low |
| Gene detail | Actionability, the rule that fired and why, what can and cannot be concluded | Each "cannot conclude" item has a type, a reason and a next step |
| Evidence explorer | Per variant: genotype, QC, input label, ClinVar accession link, classification, review stars, conditions, reasoning | *Concordant* = input and ClinVar agree; *discordant* = they disagree; *unverified* = no ClinVar match |
| Uncertainty dashboard | Bar chart of reasons, the six questions screening can never answer, and the full register | The register is the complete list of open questions with next steps |
| Agent activity log | Every step with tool, parameters and checksums; one rule decision per gene | This is the execution log the brief asks for |
| Reproducibility | Skill and rules versions, SHA-256 of input and evidence cache, findings digest, thresholds, rerun command | The same digest after an offline rerun proves the result is reproducible |
| Human review and report | Approve, amend or reject each high-priority and further-investigation finding; reviewer name; signed report | The report reads DRAFT until all 7 priority findings are reviewed and a reviewer is named. Amend and reject need a comment |

Review decisions are saved in the browser, per run. Use **Copy signed report** to take the Markdown report out; the Download button works only when `report.html` is opened from disk.

## The demo newborn

Synthetic newborn NB-SIM-0042 (male, dried blood spot, 0.4% contamination) has 3 high-priority findings, 4 for further investigation, 5 genes not assessable and 10 low priority. 13 of 15 variants were verified in ClinVar, and the analysis lists 27 open questions (24 per gene, 3 for the whole sample). Real ClinVar variants are placed at illustrative positions; the IL2RG variant is invented.

| Priority | Gene | Condition | Verdict | Why |
| --- | --- | --- | --- | --- |
| High | ABCD1 | X-linked adrenoleukodystrophy | Positive genotype | Hemizygous c.1202G>A; ClinVar says Pathogenic although the input said VUS |
| High | G6PD | G6PD deficiency | Positive genotype | Hemizygous c.653C>T (Mediterranean), ClinVar Pathogenic/Likely pathogenic |
| High | PAH | Phenylketonuria | Phase unknown | Two pathogenic variants; same or opposite copies cannot be told |
| Further investigation | BTD | Biotinidase deficiency | Uncertain | Input said Pathogenic; ClinVar shows conflicting classifications |
| Further investigation | GALT | Classic galactosemia | Uncertain | Input said Pathogenic; ClinVar shows conflicting classifications |
| Further investigation | CFTR | Cystic fibrosis | Uncertain | F508del verified (4 stars); the 5T allele could not be verified |
| Further investigation | IL2RG | X-linked SCID | Uncertain | VUS, and a heterozygous X call in a male: sample identity check |
| Not assessable | SMN1 | Spinal muscular atrophy | Not assessable | Method cannot see exon 7 deletion |
| Not assessable | CYP21A2 | Congenital adrenal hyperplasia | Not assessable | Pseudogene; deletions and conversions invisible |
| Not assessable | HBA1/HBA2 | Alpha-thalassemia | Not assessable | Deletions in duplicated genes; copy number not called |
| Not assessable | IDUA | MPS I | Not assessable | Coverage below threshold |
| Not assessable | GCDH | Glutaric acidemia type I | Not assessable | Coverage below threshold |
| Low | ACADM | MCAD deficiency | Carrier | One pathogenic variant; a second not excluded |
| Low | GAA | Pompe disease | Carrier | One pathogenic variant; a second not excluded |
| Low | HBB | Sickle cell / beta-thalassemia | Carrier | One pathogenic variant; a second not excluded |
| Low | ACADVL, ADA, FAH, IVD, MMUT, SLC22A5 | Various | No finding | No reportable variant and coverage 95% or more |
| Low | TSHR | Congenital hypothyroidism | No finding | Most cases are not genetic, so a clean result does not exclude it |

**The three stories to tell**

- **The evidence correction:** the input file called ABCD1 c.1202G>A a VUS. ClinVar (VCV000011300, 2 stars) says Pathogenic, so the agent raised it to high priority and recorded the conflict. BTD and GALT went the other way: labelled pathogenic, but ClinVar submitters disagree, so they were held back from being reported as positive.
- **Not assessable is not negative:** five genes the panel could not read are reported with the right alternative test, never as clear.
- **The refusal:** asked "Does this baby have PKU?", the agent returns CANNOT CONCLUDE, shows the PAH evidence, and names blood phenylalanine as the next test.

## How it meets the brief

Every component the brief requires maps to something you can show in the code or the portal.

| Brief component | Where it lives |
| --- | --- |
| Data input (synthetic allowed) | `demo/demo_newborn.vcf` and `rules/nbs_panel_rules.json`; any VCF via `--input` |
| AI agent that interprets the question and picks the workflow | `plan()`, logged as step 1; the ClawBio LLM agent reads `SKILL.md` to decide when to call the skill |
| ClawBio skill | `SKILL.md` with every template section, script, tests, demo data |
| Analysis engine | Sample QC, coverage, variant QC, six verdict rules, prioritisation |
| Evidence validation against credible sources | Live ClinVar lookup; concordant / discordant / unverified; review stars give strength |
| Decision support | Four priorities with actionability text and the confirmatory test per condition |
| Uncertainty management | Typed "cannot conclude" items per gene and per sample, plus six standing limits |
| Explainability | A rule and reason on every gene; evidence reasoning on every variant |
| Audit trail | `audit_log.json`: tools, parameters, checksums, one decision per gene |
| Output interface | `report.html` portal and `report.md` |
| Reproducibility | SHA-256 of input, rules and cache; identical findings digest on offline rerun |

**MVP checklist**

- [x] Upload synthetic data
- [x] Run a ClawBio skill
- [x] Retrieve evidence from a genomic database (ClinVar)
- [x] Evidence-based triage
- [x] Interactive dashboard
- [x] At least one refusal case ("Does this baby have PKU?")
- [x] Report with evidence references and an execution log

**Questions the agent explicitly refuses:** whether the newborn has the disease, will develop it, how severe it will be, whether treatment is needed, whether a VUS is causal, and whether the baby is free of genetic disorders.

## Five-minute demo script

Present slides 1 to 5, switch to the terminal and portal for the live part, then close on slides 13 and 14. Have the portal and a terminal open before you start.

| Time | Show | Say |
| --- | --- | --- |
| 0:00–0:45 | Slides 1–5 | "Newborn panel reports sound certain when they are not. We built the missing ClawBio skill that triages the panel and writes down what it cannot conclude." |
| 0:45–1:30 | Terminal: `--demo --evidence live` | "Synthetic newborn, 22 genes, 15 variants. The agent plans, checks quality and coverage, then queries ClinVar live." Point at the summary line. |
| 1:30–2:30 | Portal, Triage: click ABCD1, then BTD | "The input called ABCD1 uncertain; ClinVar says pathogenic, so the agent raised it. BTD was labelled pathogenic, but ClinVar submitters disagree, so it is held for investigation." |
| 2:30–3:15 | Portal, Cannot conclude | PAH phase unknown; SMN1, CYP21A2 and alpha-globin are not assessable, never negative; the IL2RG call in a boy needs an identity check. |
| 3:15–3:45 | Portal, Ask the agent: "Does this baby have PKU?" | "It refuses, says why, shows what the data does say, and names the next test." |
| 3:45–4:30 | Portal, Agent log and Review | Show the logged steps and the findings digest. Approve ABCD1, amend BTD with a comment, add a reviewer name: the report changes from DRAFT once all are reviewed. |
| 4:30–5:00 | Slides 13–14 | Product fit, honest limits, the closing line. |

If the venue internet is slow, run `--evidence cache` instead: the findings are identical and the digest proves it.

## Likely jury questions

| Question | Answer |
| --- | --- |
| Where is the AI agent? | The planner classifies the question and picks the workflow, logged as step 1. The ClawBio LLM agent reads `SKILL.md` to decide when to call the skill, and its Agent Boundary forbids overriding verdicts or answering refused questions. The decision rules are deterministic on purpose: clinicians can inspect and test them. |
| Is the data real? | No. The sample is synthetic. Real ClinVar variants sit at illustrative positions; the IL2RG variant is invented. |
| What if ClinVar changes? | Live runs record the retrieval date and cache the responses. A cache run reproduces the same findings digest; a new live run shows what changed. |
| Why not just use ClinVar's label? | The input and ClinVar disagreed on 3 of 15 variants. Checking caught one missed finding (ABCD1) and stopped two premature positives (BTD, GALT). |
| Why is SMN1 not assessable when it is on the panel? | Short-read sequencing cannot count SMN1 copies because SMN2 is nearly identical. Saying "no variant" would be false reassurance; the skill names the right test instead. |
| How is this different from existing ClawBio skills? | `clinical-variant-prioritizer` and `clinical-variant-reporter` classify variants for adults. None is newborn-specific, reads inheritance and coverage per gene, or lists what cannot be concluded. |
| Could a lab use it? | It runs after annotation on any annotated VCF. The panel is a versioned JSON the lab owns, and every report records rules version and checksums. Clinical use would need validation on real cohorts and regulatory review. |
| Does it diagnose? | No. It produces a screening worklist, refuses diagnostic questions, and every positive genotype says "screening result, not a diagnosis". |

## Limitations and roadmap

The skill is a research prototype on synthetic data; every limit below is also something it reports to the user as "cannot conclude".

**Limits today**

- Synthetic demo only; not validated on real newborn samples.
- The planner is rule-based; the LLM layer is the ClawBio agent that reads `SKILL.md`.
- No copy-number, phasing, repeat-expansion or mosaicism calling.
- ClinVar matching needs current (MANE) transcript names; legacy names stay unverified rather than guessed.
- GeneReviews links come from the starter rules file and sit behind a CAPTCHA, so they were not machine-checked; MedlinePlus links were checked.
- The skill does not yet call other ClawBio skills; it is designed to sit between them.

**Next steps**

1. Chain `vcf-annotator` upstream and `cnv-acmg-classifier` downstream in one orchestrated run.
2. Read biochemical screen results (phenylalanine, acylcarnitines, TREC) next to the genotype.
3. Validate on a de-identified newborn cohort and measure agreement with expert review.
4. Add population-specific allele frequencies for under-represented populations.

## Submission checklist for Sunday 6 December

Submit on Slack by 12:30; jury demos start at 13:00 and awards are at 16:00.

- [ ] Rehearse one `--evidence live` run on the venue internet; keep `--evidence cache` as the fallback
- [ ] `pip install requests` on the demo laptop
- [ ] Run the tests: `python -m unittest discover -s tests -v` (14 pass)
- [ ] Regenerate `examples/demo_output` and open `report.html` locally
- [ ] Clear any practice review decisions in the portal before the demo
- [ ] Confirm with a mentor that the rule-based planner meets their definition of "AI agent"
- [ ] Re-check clawbio.ai/skills for any new newborn skill
- [ ] Share the pitch deck, portal and this guide, then post the links and the skill folder on Slack by 12:30
- [ ] Rehearse the five-minute script once with a timer
