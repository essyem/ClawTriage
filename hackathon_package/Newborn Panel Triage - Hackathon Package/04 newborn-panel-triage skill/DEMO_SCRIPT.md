# Jury demo script (5 minutes)

**One-line pitch:** "Genomic newborn screening reports often sound certain when they are not. Our ClawBio skill triages a newborn gene panel, checks every variant against ClinVar, and writes down what cannot be concluded: why, and which test would settle it. Every finding is explainable, every conclusion traceable, every uncertainty visible."

## 1. Run the agent (45 s): terminal
```bash
python newborn_panel_triage.py --demo --evidence live --output out
```
Say: "Synthetic newborn, 22 genes, 15 variants. The agent plans the workflow, checks quality and coverage, then queries ClinVar live for every variant." Point at the summary line: *13/15 verified, 3 high, 4 investigate, 5 not assessable, 27 open questions.*

## 2. The evidence story (60 s): portal, Triage, click ABCD1
"The input file called this ABCD1 variant *uncertain*. ClinVar, with 2-star review, says *Pathogenic*. The agent didn't trust the input. It corrected the call, raised it to high priority and flagged the conflict." Then click **BTD**: "Here the input said pathogenic, but ClinVar submitters disagree. So the agent sends it for investigation instead of reporting it as a positive."

## 3. What cannot be concluded (60 s): Cannot conclude section
- **PAH:** two pathogenic variants, but we can't tell if they're on the same copy. Phase unknown; parental testing settles it.
- **SMN1, CYP21A2, alpha-globin:** "Not assessable, never 'negative'. The method can't see these genes; here is the right test."
- **IL2RG:** heterozygous X call in a boy → identity/sex check.
- The bar chart shows *why* things can't be concluded.

## 4. The refusal (45 s): Ask the agent
Click *"Does this baby have PKU?"* → **CANNOT CONCLUDE**, with what the data does show and the confirmatory test (blood phenylalanine). Then *"Is the baby free of genetic disorders?"* → refused.

## 5. Trust and reproducibility (45 s): Agent log section
"Every step, tool and parameter is logged, plus one rule decision per gene. Input, rules and evidence are hashed. Rerun offline from the cache and the findings digest is identical."
```bash
bash out/reproducibility/commands.sh   # or: --evidence cache
```

## 6. Human in the loop (30 s): Review & report
Approve ABCD1, amend BTD with a comment, enter a reviewer name. The report changes from DRAFT to SIGNED only when every priority finding is reviewed. Copy the signed report.

## Product angle (close)
"It drops into a lab pipeline after variant annotation. Rules are a versioned JSON a lab can edit. The evidence cache makes results auditable. The output is a review worklist, not a diagnosis."

## Likely jury questions
- *Where's the AI?* The planner routes the question and picks the workflow. The ClawBio LLM agent calls the skill via SKILL.md and must respect the Agent Boundary: it can't override verdicts or answer refused questions.
- *Is the data real?* Synthetic sample. Real ClinVar variants at illustrative positions; the IL2RG variant is invented.
- *What if ClinVar changes?* Live runs record the retrieval date; cache runs reproduce exactly.
