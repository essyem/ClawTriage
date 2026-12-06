# ClawTriage — 3-Minute Hackathon Presentation Script

**Target time:** 3:00 (approx. 400 words)

---

### [0:00 – 0:35] Hook & Problem
> "In newborn genomic screening and pharmacogenomics, the most dangerous mistake isn't missing a variant—it's **mistaking 'no data' for 'normal.'**
>
> Short-read panels can't see `SMN1` deletions, `CYP21A2` conversions, or unphased `PAH` variants. And in pharmacogenomics—like the ClawBio PharmGx report—some diplotypes are indeterminate, while critical NICU genes like `MT-RNR1` for gentamicin-induced deafness aren't even on the panel.
>
> Clinicians don't just need a list of variants. They need a **sign-out sheet that tells them what they can rely on, what they cannot conclude, and what test settles it.**"

---

### [0:35 – 1:15] Introducing ClawTriage
> "That's why we built **ClawTriage**—a Django, HTMX, and Bootstrap 5 web application that ingests a **newborn panel VCF** alongside a **ClawBio PharmGx `report.md`** and produces an instant, auditable triage report.
>
> At the top, the **Triage Meter** splits all 39 genes into three buckets: **Can conclude**, **Cannot conclude**, and **Could not be assessed**. Right beside it, the **Why-Not bars** show *why*—whether it's unknown phase, low coverage, a method limitation, or a failed quality check."

---

### [1:15 – 2:15] Live Demo
> "Let's look at our demo newborn, `NB-SIM-0042`:
> - On the **Gene Board**, I can filter to *Cannot conclude* and click **`PAH`**—HTMX loads the sticky detail panel on the right. We see two pathogenic variants, both passing QC, so the verdict is **Phase unknown**. The next step is crystal clear: *parental testing and blood phenylalanine now*.
> - Scrolling down to the **Open Questions Register**, every unresolved item—including whole-sample limits—is logged with its reason and confirmatory test.
> - Below that, the **Medication Safety Audit** checks all 59 drugs from the ClawBio PharmGx report against CPIC rules, flagging overstated calls like Warfarin and indeterminate high-stakes genes like `DPYD` and `TPMT`.
> - Finally, every upload is hashed with **SHA-256** and recorded in our live, HTMX-filterable **Audit Log** (`/audit/`)."

---

### [2:15 – 3:00] Wrap-Up
> "ClawTriage never guesses when evidence is missing, never reports an unassessed gene as normal, and gives clinicians a reproducible, one-click sign-out workflow.
>
> Thank you—we're happy to take questions!"
