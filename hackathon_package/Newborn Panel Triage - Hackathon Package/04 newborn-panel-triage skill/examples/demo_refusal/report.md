# Newborn Panel Triage Report

**Sample**: NB-SIM-0042  
**Reported sex**: M  
**Sample type**: DBS  
**Input**: `demo_newborn.vcf` (SHA-256 `4ed55a8e727a16f7b9ffb95036a9bdb4a834baafedfb61841cd226c5e48d53e1`)  
**Rules**: 2026.12-nb-v2 (SHA-256 `0887fa2f5bfecfe6…`)  
**Evidence**: NCBI ClinVar (E-utilities esearch/esummary), mode `cache`  
**Skill**: newborn-panel-triage v0.1.0 · run 2026-12-05T13:23:21Z

> ClawBio is a research tool. Not a medical device. Screening genotypes do not establish a diagnosis; every finding requires confirmatory testing and specialist review.

---

## Screening overview

| Indicator | Result |
|---|---|
| Genes screened | 22 |
| Variants identified | 15 |
| Variants passing QC | 13 |
| Variants verified in ClinVar | 13 |
| High-priority review findings | 3 |
| Findings requiring further investigation | 4 |
| Genes not assessable | 5 |
| Low-priority results | 10 |
| Conflicting evidence | 3 |
| Open questions (cannot conclude) | 27 |
| Confirmed clinical diagnoses | Not established (screening only) |

## Question asked

**Q:** Does this baby have PKU?

**CANNOT_CONCLUDE**: I cannot answer this from screening data. Screening genotypes alone cannot establish a diagnosis. Confirmatory biochemical or clinical testing is required.

- PAH (Phenylketonuria (PKU)): Phase unknown. Rule R-phase_unknown: two heterozygous pathogenic variants; cis/trans phase not determinable from unphased short reads. PAH c.1222C>T (p.Arg408Trp): heterozygous, Pathogenic (ClinVar VCV000000577.156); passes QC (depth 88, GQ 99); PAH c.1066-11G>A: heterozygous, Pathogenic (ClinVar VCV000000607.161); passes QC (depth 74, GQ 99). Open: Whether the two PAH variants are on different copies (in trans).

Next steps: Blood phenylalanine

## Triage by priority

### High priority: specialist review now (3)

| Gene | Condition | Inheritance | Verdict | Why (rule) | Action |
|---|---|---|---|---|---|
| ABCD1 | X-linked adrenoleukodystrophy | X-linked | Positive genotype | Rule R-positive_genotype: hemizygous pathogenic variant in a male (X-linked). | Specialist review and confirmatory testing now |
| G6PD | G6PD Deficiency | X-linked | Positive genotype | Rule R-positive_genotype: hemizygous pathogenic variant in a male (X-linked). | Specialist review and confirmatory testing now |
| PAH | Phenylketonuria (PKU) | Autosomal Recessive | Phase unknown | Rule R-phase_unknown: two heterozygous pathogenic variants; cis/trans phase not determinable from unphased short reads. | Specialist review and confirmatory testing now |

### Further investigation (4)

| Gene | Condition | Inheritance | Verdict | Why (rule) | Action |
|---|---|---|---|---|---|
| BTD | Biotinidase deficiency | Autosomal Recessive | Uncertain | Rule R-uncertain: variant of uncertain significance, conflicting evidence or failed quality check present. | Further investigation before reporting |
| CFTR | Cystic Fibrosis | Autosomal Recessive | Uncertain | Rule R-uncertain: variant of uncertain significance, conflicting evidence or failed quality check present. | Further investigation before reporting |
| GALT | Classic galactosemia | Autosomal Recessive | Uncertain | Rule R-uncertain: variant of uncertain significance, conflicting evidence or failed quality check present. | Further investigation before reporting |
| IL2RG | X-linked SCID | X-linked | Uncertain | Rule R-uncertain: variant of uncertain significance, conflicting evidence or failed quality check present. | Further investigation before reporting |

### Not assessable: do not read as negative (5)

| Gene | Condition | Inheritance | Verdict | Why (rule) | Action |
|---|---|---|---|---|---|
| CYP21A2 | Congenital Adrenal Hyperplasia | Autosomal Recessive | Not assessable | Rule R-not_assessable: method cannot assess this gene reliably. | Alternative assay required; do not report as negative |
| GCDH | Glutaric acidemia type I | Autosomal Recessive | Not assessable | Rule R-not_assessable: coverage below threshold or not reported. | Alternative assay required; do not report as negative |
| HBA1/HBA2 | Alpha-thalassemia | Autosomal Recessive | Not assessable | Rule R-not_assessable: method cannot assess this gene reliably. | Alternative assay required; do not report as negative |
| IDUA | MPS I | Autosomal Recessive | Not assessable | Rule R-not_assessable: coverage below threshold or not reported. | Alternative assay required; do not report as negative |
| SMN1 | Spinal muscular atrophy | Autosomal Recessive | Not assessable | Rule R-not_assessable: method cannot assess this gene reliably. | Alternative assay required; do not report as negative |

### Low priority (10)

| Gene | Condition | Inheritance | Verdict | Why (rule) | Action |
|---|---|---|---|---|---|
| ACADM | MCAD deficiency | Autosomal Recessive | Carrier | Rule R-carrier: single heterozygous pathogenic variant in an autosomal recessive gene. | No immediate action from this panel |
| ACADVL | VLCAD deficiency | Autosomal Recessive | No finding | Rule R-no_finding: no reportable variant and coverage 98.9% >= 95.0%. | No immediate action from this panel |
| ADA | ADA-SCID | Autosomal Recessive | No finding | Rule R-no_finding: no reportable variant and coverage 98.2% >= 95.0%. | No immediate action from this panel |
| FAH | Tyrosinemia type I | Autosomal Recessive | No finding | Rule R-no_finding: no reportable variant and coverage 99.2% >= 95.0%. | No immediate action from this panel |
| GAA | Pompe disease | Autosomal Recessive | Carrier | Rule R-carrier: single heterozygous pathogenic variant in an autosomal recessive gene. | No immediate action from this panel |
| HBB | Sickle cell disease / beta-thalassemia | Autosomal Recessive | Carrier | Rule R-carrier: single heterozygous pathogenic variant in an autosomal recessive gene. | No immediate action from this panel |
| IVD | Isovaleric acidemia | Autosomal Recessive | No finding | Rule R-no_finding: no reportable variant and coverage 98.7% >= 95.0%. | No immediate action from this panel |
| MMUT | Methylmalonic acidemia | Autosomal Recessive | No finding | Rule R-no_finding: no reportable variant and coverage 99.5% >= 95.0%. | No immediate action from this panel |
| SLC22A5 | Carnitine uptake defect | Autosomal Recessive | No finding | Rule R-no_finding: no reportable variant and coverage 99.4% >= 95.0%. | No immediate action from this panel |
| TSHR | Congenital Hypothyroidism | Autosomal Recessive | No finding | Rule R-no_finding: no reportable variant and coverage 97.0% >= 95.0%. | No immediate action from this panel |

## Variant evidence

| Variant | Zygosity | QC | Input claim | ClinVar | Review | Concordance |
|---|---|---|---|---|---|---|
| ABCD1 c.1202G>A p.Arg401Gln | hemizygous | pass | Uncertain significance | [VCV000011300.32](https://www.ncbi.nlm.nih.gov/clinvar/variation/11300/) Pathogenic | 2/4 – criteria provided, multiple submitters, no conflicts | discordant |
| G6PD c.653C>T p.Ser218Phe | hemizygous | pass | Pathogenic | [VCV000100057.138](https://www.ncbi.nlm.nih.gov/clinvar/variation/100057/) Pathogenic/Likely pathogenic | 2/4 – criteria provided, multiple submitters, no conflicts | concordant |
| PAH c.1222C>T p.Arg408Trp | heterozygous | pass | Pathogenic | [VCV000000577.156](https://www.ncbi.nlm.nih.gov/clinvar/variation/577/) Pathogenic | 3/4 – reviewed by expert panel | concordant |
| PAH c.1066-11G>A  | heterozygous | pass | Pathogenic | [VCV000000607.161](https://www.ncbi.nlm.nih.gov/clinvar/variation/607/) Pathogenic | 3/4 – reviewed by expert panel | concordant |
| BTD c.1270G>C p.Asp424His | homozygous | pass | Pathogenic | [VCV000001900.126](https://www.ncbi.nlm.nih.gov/clinvar/variation/1900/) Conflicting classifications of pathogenicity | 1/4 – criteria provided, conflicting classifications | discordant |
| CFTR c.1210-34TG[11]T[5]  | heterozygous | pass | Conflicting classifications | not verified (not_found) | – | unverified |
| CFTR c.1521_1523del p.Phe508del | heterozygous | pass | Pathogenic | [VCV000007105.216](https://www.ncbi.nlm.nih.gov/clinvar/variation/7105/) Pathogenic | 4/4 – practice guideline | concordant |
| GALT c.563A>G p.Gln188Arg | heterozygous | FAIL: FILTER=LowQual; read depth 12.0 < 20; genotype quality 25.0 < 30 | Pathogenic | [VCV000003614.145](https://www.ncbi.nlm.nih.gov/clinvar/variation/3614/) Conflicting classifications of pathogenicity | 1/4 – criteria provided, conflicting classifications | discordant |
| IL2RG c.854C>T p.Ala285Val | heterozygous | FAIL: allele balance 0.23 outside 0.25-0.75; heterozygous call on the X chromosome of a male sample (biologically implausible) | Uncertain significance | not verified (not_found) | – | unverified |
| IDUA c.1081G>A p.Ala361Thr | heterozygous | pass | Benign | [VCV000092624.46](https://www.ncbi.nlm.nih.gov/clinvar/variation/92624/) Benign | 3/4 – reviewed by expert panel | concordant |
| ACADM c.985A>G p.Lys329Glu | heterozygous | pass | Pathogenic | [VCV000003586.140](https://www.ncbi.nlm.nih.gov/clinvar/variation/3586/) Pathogenic/Likely pathogenic | 2/4 – criteria provided, multiple submitters, no conflicts | concordant |
| GAA c.-32-13T>G  | heterozygous | pass | Pathogenic | [VCV000004027.146](https://www.ncbi.nlm.nih.gov/clinvar/variation/4027/) Pathogenic | 3/4 – reviewed by expert panel | concordant |
| HBB c.20A>T p.Glu7Val | heterozygous | pass | Pathogenic | [VCV000015333.185](https://www.ncbi.nlm.nih.gov/clinvar/variation/15333/) Pathogenic | 2/4 – criteria provided, multiple submitters, no conflicts | concordant |
| MMUT c.2011A>G p.Ile671Val | heterozygous | pass | Benign | [VCV000092685.43](https://www.ncbi.nlm.nih.gov/clinvar/variation/92685/) Benign | 2/4 – criteria provided, multiple submitters, no conflicts | concordant |
| SLC22A5 c.135C>T p.(=) | homozygous | pass | Likely benign | [VCV001094751.9](https://www.ncbi.nlm.nih.gov/clinvar/variation/1094751/) Likely benign | 1/4 – criteria provided, single submitter | concordant |

## What cannot be concluded

| Gene | Reason | Cannot conclude | Why | Next step |
|---|---|---|---|---|
| ABCD1 | Genotype is not phenotype | Whether the baby is affected now, and how severely | A genotype predicts risk; it does not measure the metabolite, enzyme or clinical state | C26:0-lysophosphatidylcholine |
| ABCD1 | Conflicting evidence | Which classification of ABCD1 c.1202G>A (p.Arg401Gln) is correct | Input says 'Uncertain significance', ClinVar VCV000011300.32 says 'Pathogenic' | Specialist variant review before reporting |
| ABCD1 | Low coverage | Variants in the 7.0% of ABCD1 targets read below 20x | 93.0% of target bases at >=20x, below the 95% threshold | Fill-in Sanger or recapture; C26:0-lysophosphatidylcholine |
| G6PD | Genotype is not phenotype | Whether the baby is affected now, and how severely | A genotype predicts risk; it does not measure the metabolite, enzyme or clinical state | G6PD enzyme activity |
| G6PD | Genotype is not phenotype | What G6PD c.653C>T (p.Ser218Phe) means for this baby | G6PD Mediterranean (legacy name c.563C>T p.Ser188Phe) | G6PD enzyme activity |
| PAH | Phase unknown | Whether the two PAH variants are on different copies (in trans) | Unphased short-read data: in trans means likely affected, in cis means carrier only | Parental testing or long-read phasing; Blood phenylalanine without waiting |
| BTD | Uncertain variant | Clinical significance of BTD c.1270G>C (p.Asp424His) | Conflicting classifications of pathogenicity; ClinVar VCV000001900.126 | Serum biotinidase activity; family segregation; periodic reclassification review |
| BTD | Conflicting evidence | Which classification of BTD c.1270G>C (p.Asp424His) is correct | Input says 'Pathogenic', ClinVar VCV000001900.126 says 'Conflicting classifications of pathogenicity' | Specialist variant review before reporting |
| BTD | Genotype is not phenotype | What BTD c.1270G>C (p.Asp424His) means for this baby | Partial-deficiency allele (legacy name D444H): homozygotes usually keep about 50% enzyme activity and are often asymptomatic | Serum biotinidase activity |
| CFTR | Uncertain variant | Clinical significance of CFTR c.1210-34TG[11]T[5] | Conflicting classifications; not found in ClinVar | IRT, then sweat chloride; family segregation; periodic reclassification review |
| CFTR | Genotype is not phenotype | What CFTR c.1210-34TG[11]T[5] means for this baby | 5T variant of varying clinical consequence: penetrance depends on the TG repeat and what is in cis | IRT, then sweat chloride |
| GALT | Failed quality check | Whether GALT c.563A>G (p.Gln188Arg) is real | FILTER=LowQual; read depth 12.0 < 20; genotype quality 25.0 < 30 | Orthogonal confirmation (Sanger) or repeat sample; GALT enzyme activity |
| GALT | Conflicting evidence | Which classification of GALT c.563A>G (p.Gln188Arg) is correct | Input says 'Pathogenic', ClinVar VCV000003614.145 says 'Conflicting classifications of pathogenicity' | Specialist variant review before reporting |
| IL2RG | Failed quality check | Whether IL2RG c.854C>T (p.Ala285Val) is real | allele balance 0.23 outside 0.25-0.75; heterozygous call on the X chromosome of a male sample (biologically implausible) | Check sample identity and sex; repeat extraction; TREC assay, lymphocyte subsets |
| CYP21A2 | Method cannot see it | CYP21A2 deletions, gene conversions and chimeras | The pseudogene CYP21A1P is about 98% identical; most disease alleles derive from it and are invisible to short reads | 17-OHP (second-tier LC-MS/MS); long-range PCR or long-read sequencing |
| GCDH | Low coverage | Variants in the 11.1% of GCDH targets read below 20x | 88.9% of target bases at >=20x, below the 95% threshold | Fill-in Sanger or recapture; Acylcarnitines (C5DC) |
| HBA1/HBA2 | Method cannot see it | Alpha-globin gene deletions (-alpha3.7, --SEA and others) | Alpha-thalassemia is mostly caused by deletions in a duplicated, highly similar region; short-read variant calling cannot count gene copies | Gap-PCR or MLPA; Hb Bart's on the biochemical screen |
| IDUA | Low coverage | Variants in the 17.6% of IDUA targets read below 20x | 82.4% of target bases at >=20x, below the 95% threshold | Fill-in Sanger or recapture; IDUA enzyme activity |
| SMN1 | Method cannot see it | SMN1 exon 7 homozygous deletion (the cause of about 95% of SMA) | SMN2 differs from SMN1 by a few bases, so reads map ambiguously and copy number is not called from short-read panel data | SMN1 qPCR or MLPA, with SMN2 copy number |
| ACADM | Second variant not excluded | Whether a second ACADM variant is present | Deep intronic, regulatory and exon-level deletion variants are outside what the panel detects | Acylcarnitine profile (C8) if clinically indicated |
| GAA | Second variant not excluded | Whether a second GAA variant is present | Deep intronic, regulatory and exon-level deletion variants are outside what the panel detects | GAA enzyme activity if clinically indicated |
| GAA | Genotype is not phenotype | What GAA c.-32-13T>G means for this baby | Late-onset Pompe allele: age of onset and severity cannot be predicted | GAA enzyme activity |
| HBB | Second variant not excluded | Whether a second HBB variant is present | Deep intronic, regulatory and exon-level deletion variants are outside what the panel detects | Hb HPLC or electrophoresis if clinically indicated |
| TSHR | Genotype is not phenotype | Whether congenital hypothyroidism is excluded | Most congenital hypothyroidism is not monogenic (thyroid dysgenesis), so a clean TSHR result does not exclude it | TSH and free T4 |
| Whole sample | Failed quality check | Sample identity and genetic sex | Heterozygous X-chromosome call in a sample reported as male: sex mismatch, XXY, contamination or artefact cannot be told apart | Sex check (X/Y markers), confirm sample identity |
| Whole sample | Method cannot see it | Copy-number changes, structural variants, repeat expansions, low-level mosaicism | Not called by this pipeline | CNV-aware analysis or MLPA where clinically relevant |
| Whole sample | Not tested | Conditions outside the 22 panel genes | Not on the panel | Standard newborn blood-spot biochemistry |

### Questions this report cannot answer

- **Does the newborn have a disease?** Screening genotypes alone cannot establish a diagnosis. Confirmatory biochemical or clinical testing is required.
- **Will the newborn develop the condition?** Penetrance, modifier genes and environment are not measured by this panel.
- **How severe will the disease be?** Severity cannot be reliably predicted from genotype alone.
- **Does the newborn require treatment?** Treatment decisions require clinical assessment and confirmed diagnosis.
- **Is an uncertain variant disease-causing?** Insufficient evidence currently prevents classification; it may be reclassified later.
- **Is the newborn free from genetic disorders?** A negative panel cannot exclude conditions outside the panel, structural variants, repeat expansions, low-level mosaicism or variants in poorly covered regions.

## Agent activity log

| # | Step | Tool | Result |
|---|---|---|---|
| 1 | plan | planner (rule-based intent routing) | intent=diagnosis; refuse_diagnostic_answer=True; workflow=validate_input > sample_qc > coverage_check > variant_qc > evidence_retrieval > evidence_validation > gene_triage > prioritisation > uncertainty_analysis > report |
| 2 | load_rules | load_rules | rules_version 2026.12-nb-v2, 22 genes |
| 3 | validate_input | parse_vcf | sample NB-SIM-0042: 15 records, coverage for 22 genes |
| 4 | sample_qc | sample_qc | reported sex M; contamination 0.004 |
| 5 | coverage_check | coverage_check | 16/22 genes meet threshold; below or missing: HBA1/HBA2, IDUA, ABCD1, SMN1, CYP21A2, GCDH |
| 6 | variant_qc | variant_qc | 13/15 panel variants pass QC |
| 7 | evidence_retrieval | ClinVar via NCBI E-utilities (esearch + esummary) | 13/15 variants matched a ClinVar record; 0 live API calls; 0.0s |
| 8 | evidence_validation | validate_evidence (input claim vs ClinVar, review-status stars, condition match) | concordant: 10, discordant: 3, unverified: 2 |
| 9 | gene_triage | triage_gene (rule engine R-*) | 22 genes triaged; 22 rule decisions recorded |
| 10 | prioritisation | prioritise | high: 3, investigate: 4, not_assessable: 5, low: 10 |
| 11 | uncertainty_analysis | uncertainty_analysis | 27 open questions (24 gene-level, 3 sample-level) |
| 12 | answer_question | answer_question | status=CANNOT_CONCLUDE |

## Sources

- NCBI ClinVar: https://www.ncbi.nlm.nih.gov/clinvar/ (accessed via E-utilities)
- ABCD1: https://medlineplus.gov/genetics/gene/abcd1/
- G6PD: https://www.ncbi.nlm.nih.gov/books/NBK1378/, https://medlineplus.gov/genetics/gene/g6pd/
- PAH: https://www.ncbi.nlm.nih.gov/books/NBK1504/, https://medlineplus.gov/genetics/gene/pah/
- BTD: https://medlineplus.gov/genetics/gene/btd/
- CFTR: https://www.ncbi.nlm.nih.gov/books/NBK1250/, https://medlineplus.gov/genetics/gene/cftr/
- GALT: https://medlineplus.gov/genetics/gene/galt/
- IL2RG: https://medlineplus.gov/genetics/gene/il2rg/
- CYP21A2: https://www.ncbi.nlm.nih.gov/books/NBK1171/, https://medlineplus.gov/genetics/gene/cyp21a2/
- GCDH: https://medlineplus.gov/genetics/gene/gcdh/
- HBA1/HBA2: https://medlineplus.gov/genetics/gene/hba1/
- IDUA: https://medlineplus.gov/genetics/gene/idua/
- SMN1: https://medlineplus.gov/genetics/gene/smn1/
- ACADM: https://medlineplus.gov/genetics/gene/acadm/
- ACADVL: https://medlineplus.gov/genetics/gene/acadvl/
- ADA: https://medlineplus.gov/genetics/gene/ada/
- FAH: https://medlineplus.gov/genetics/gene/fah/
- GAA: https://medlineplus.gov/genetics/gene/gaa/
- HBB: https://medlineplus.gov/genetics/gene/hbb/
- IVD: https://medlineplus.gov/genetics/gene/ivd/
- MMUT: https://medlineplus.gov/genetics/gene/mmut/
- SLC22A5: https://medlineplus.gov/genetics/gene/slc22a5/
- TSHR: https://www.ncbi.nlm.nih.gov/books/NBK1467/, https://medlineplus.gov/genetics/gene/tshr/

## Reproducibility

```bash
python newborn_panel_triage.py --demo --evidence cache --output examples/demo_refusal --question 'Does this baby have PKU?'
```

Findings digest: `ad8d1b0cfa21d8dba3203a79669549bcec3b0db7641dce15dfa4fa5289cabeed`. Rerun with `--evidence cache` to reproduce offline from the saved ClinVar responses.

## Human review

Prepared by: ______________  Reviewed by: ______________  Decision: approve / amend / reject  Date: ________
