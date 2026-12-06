#!/usr/bin/env bash
# Exact command for this run
python newborn_panel_triage.py --demo --evidence cache --output examples/demo_refusal --question 'Does this baby have PKU?'
# Offline, fully reproducible rerun from cached ClinVar evidence:
python newborn_panel_triage.py --demo --evidence cache --output examples/demo_refusal --question 'Does this baby have PKU?'
