# ClawTriage — Hackathon Pitch Deck

---

## Slide 1: Title
**ClawTriage**
*Every gene gets a verdict. Every open question gets a next step.*

- **Track:** Sidra / ClawBio Hackathon
- **Stack:** Django · HTMX · Bootstrap 5 · SQLite
- **Repo:** `https://github.com/essyem/ClawTriage`

---

## Slide 2: The Problem
- Newborn genomic screening & pharmacogenomic (PGx) reports often hide **uncertainty** behind "negative" or "normal" summaries.
- **Real clinical risks:**
  - Twin/pseudogene loci (`SMN1`, `CYP21A2`, `HBA1/HBA2`) cannot be called by short-read panels.
  - Unphased compound heterozygotes (`PAH`) look like carriers unless flagged.
  - DTC/23andMe PGx reports (`ClawBio PharmGx`) have unmapped diplotypes (`CYP2C19`, `DPYD`, `TPMT`) and missing high-risk genes (`MT-RNR1` for gentamicin deafness in NICU).

---

## Slide 3: The Solution — ClawTriage
A clinical sign-out & triage web app that turns raw **Newborn Panel VCFs** + **ClawBio PharmGx `report.md`** into a transparent, auditable sign-out sheet:
1. **Triage Meter:** Splits every gene into **Can conclude**, **Cannot conclude**, and **Could not be assessed**.
2. **Why-Not Breakdown:** Quantifies exact blockers (*Phase unknown*, *Low coverage*, *Method cannot see it*, *Failed QC*, *Not tested*).
3. **Actionable Next Steps:** Every open question is paired with the exact confirmatory test (e.g., *Parental phasing*, *MLPA*, *17-OHP*, *Blood phenylalanine*).
4. **Drug-by-Drug Audit:** Cross-checks ClawBio PGx recommendations against CPIC rules.
5. **Reproducibility & Audit Trail:** Deterministic SHA-256 hashes for every VCF & PGx input + live HTMX Audit Log (`/audit/`).

---

## Slide 4: Live Demo Walkthrough
- **Simulated Newborn (`NB-SIM-0042`):** 22 screening genes + 17 PGx genes + 59 drug audits.
- **Click any gene row (HTMX):** Sticky detail pane shows *What we can say*, *What we cannot conclude*, and raw variant calls (`GT`, `DP`, `GQ`).
- **Upload (`/upload/`):** Drop any `.vcf` or ClawBio `report.md` to triage in seconds.
- **Audit Log (`/audit/`):** Real-time HTMX filtering by action or sample ID.

---

## Slide 5: Impact & Next Steps
- **Zero false reassurance:** "Not assessed" is never reported as "normal."
- **Built for Qatar & NICU workflows:** Ready for Sidra/clinical research sign-out, with RBAC demo roles (`clinician_demo`, `researcher_demo`, `admin_demo`).
- **Next:** Integrate long-read/MLPA reflex ordering and FHIR/HL7 export.
