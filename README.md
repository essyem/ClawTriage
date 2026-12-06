# ClawTriage

**An auditable newborn genomic screening and pharmacogenomics triage sign-out application.**

ClawTriage ingests a **newborn panel VCF** alongside a **ClawBio PharmGx `report.md`** and produces an instant, auditable clinical triage report—ensuring that missing data, low coverage, unphased variants, or method limitations are never mistaken for "normal."

---

## Key Features

- **Triage Meter & Why-Not Breakdown** — Categorizes all 39 assessed genes into **Can conclude**, **Cannot conclude**, and **Could not be assessed**, with a visual breakdown of why (unknown phase, low coverage, method limitation, or failed QC).
- **Interactive Gene Board** — Filter genes by triage status and inspect variant-level details, QC metrics, and recommended confirmatory next steps via an HTMX-powered detail panel.
- **Open Questions Register** — Logs every unresolved gene and whole-sample limitation with its underlying reason and the confirmatory test required to settle it.
- **Medication Safety Audit** — Cross-checks drugs from the ClawBio PharmGx report against CPIC rules, flagging overstated calls and indeterminate high-stakes pharmacogenes (e.g., `DPYD`, `TPMT`).
- **Reproducible Audit Log (`/audit/`)** — Hashes every uploaded file with **SHA-256** and records an HTMX-filterable audit trail.

---

## Tech Stack

- **Backend:** Python, Django (`6.1.4`)
- **Frontend:** HTMX, Bootstrap 5
- **Database:** SQLite (`db.sqlite3`)

---

## Quick Start

1. **Clone the repository**
   ```bash
   git clone https://github.com/essyem/ClawTriage.git
   cd ClawTriage
   ```

2. **Create and activate a virtual environment**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run migrations & start the development server**
   ```bash
   python manage.py migrate
   python manage.py runserver
   ```

5. Open `http://127.0.0.1:8000/` in your browser.

---

## Project Structure

```text
ClawTriage/
├── apps/
│   └── triage/          # Core triage app (models, views, parsers, audit)
├── config/              # Django project settings and URL routing
├── doc/                 # Presentation script, pitch deck, and sample outputs
├── hackathon_package/   # Hackathon submission materials
├── static/              # Static assets
├── templates/           # Django & HTMX templates
├── manage.py
└── requirements.txt
```

---

## Acknowledgments

Built with gratitude to **ClawBio** and our entire **team** for the support, collaboration, and feedback throughout development.

---

## License

This project is licensed under the [MIT License](LICENSE).
