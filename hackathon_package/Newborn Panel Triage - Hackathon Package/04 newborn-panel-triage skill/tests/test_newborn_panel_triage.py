"""Tests for the newborn-panel-triage skill. Run: python -m unittest discover -s tests -v
All tests use --evidence cache (offline, deterministic) or --evidence off."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL))
import newborn_panel_triage as nbs  # noqa: E402

HEADER = ("##fileformat=VCFv4.2\n##SAMPLE_META=<ID=T1,ReportedSex={sex},Contamination=0.004,SampleType=DBS>\n{cov}"
          "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tT1\n")


def vcf(records, sex="M", cov=None):
    cov = cov if cov is not None else {g: 99 for g in json.loads(nbs.DEFAULT_RULES.read_text())["genes"]}
    covl = "".join(f"##PANEL_COVERAGE=<Gene={g},MeanDP=100,Pct20x={p}>\n" for g, p in cov.items())
    return HEADER.format(sex=sex, cov=covl) + "".join(
        f"{c}\t1\t.\tN\tN\t99\t{flt}\tGENE={g};HGVSc={h};CLNSIG={s}\tGT:DP:GQ:AD\t{gt}:{dp}:{gq}:{ad}\n"
        for c, g, h, s, gt, dp, gq, ad, flt in records)


def run_text(text, **kw):
    d = Path(tempfile.mkdtemp())
    p = d / "in.vcf"
    p.write_text(text, encoding="utf-8")
    return nbs.run(p, d / "out", evidence=kw.pop("evidence", "off"), cache_path=d / "cache.json", **kw)


def gene(r, g):
    return next(x for x in r["genes"] if x["gene"] == g)


class TestRules(unittest.TestCase):
    def test_starter_rules_format_loads(self):
        rules = nbs.load_rules(nbs.DEFAULT_RULES)
        self.assertGreaterEqual(len(rules["genes"]), 22)
        self.assertEqual(rules["genes"]["G6PD"]["inheritance"], "XL")
        self.assertEqual(rules["genes"]["PAH"]["inheritance"], "AR")

    def test_inheritance_normalisation(self):
        self.assertEqual(nbs.normalise_inheritance("Autosomal Recessive"), "AR")
        self.assertEqual(nbs.normalise_inheritance("X-linked"), "XL")
        self.assertEqual(nbs.normalise_inheritance("mystery"), "?")


class TestTriageRules(unittest.TestCase):
    def test_two_het_pathogenic_is_phase_unknown_not_positive(self):
        r = run_text(vcf([("chr12", "PAH", "c.1", "Pathogenic", "0/1", 80, 99, "40,40", "PASS"),
                          ("chr12", "PAH", "c.2", "Pathogenic", "0/1", 80, 99, "40,40", "PASS")]))
        g = gene(r, "PAH")
        self.assertEqual(g["verdict"], "phase_unknown")
        self.assertEqual(g["priority"], "high")
        self.assertTrue(any(c["type"] == "Phase unknown" for c in g["cannot_conclude"]))

    def test_hemizygous_male_xlinked_is_positive(self):
        g = gene(run_text(vcf([("chrX", "G6PD", "c.9", "Pathogenic", "1", 90, 99, "0,90", "PASS")])), "G6PD")
        self.assertEqual(g["verdict"], "positive_genotype")

    def test_low_depth_call_is_uncertain_not_positive(self):
        g = gene(run_text(vcf([("chr9", "GALT", "c.3", "Pathogenic", "1/1", 12, 25, "0,12", "LowQual")])), "GALT")
        self.assertEqual(g["verdict"], "uncertain")
        self.assertTrue(any(c["type"] == "Failed quality check" for c in g["cannot_conclude"]))

    def test_het_call_on_male_x_is_flagged(self):
        r = run_text(vcf([("chrX", "IL2RG", "c.4", "Uncertain_significance", "0/1", 40, 60, "31,9", "PASS")]))
        self.assertEqual(gene(r, "IL2RG")["verdict"], "uncertain")
        self.assertTrue(any("genetic sex" in s["what"] for s in r["sample_limits"]))

    def test_single_het_is_carrier_with_open_question(self):
        g = gene(run_text(vcf([("chr1", "ACADM", "c.5", "Pathogenic", "0/1", 90, 99, "45,45", "PASS")])), "ACADM")
        self.assertEqual(g["verdict"], "carrier")
        self.assertTrue(any(c["type"] == "Second variant not excluded" for c in g["cannot_conclude"]))

    def test_missing_coverage_never_reported_as_no_finding(self):
        r = run_text(vcf([], cov={"PAH": 99}))
        self.assertEqual(gene(r, "PAH")["verdict"], "no_finding")
        self.assertEqual(gene(r, "ACADM")["verdict"], "not_assessable")

    def test_technically_limited_gene_is_never_negative(self):
        self.assertEqual(gene(run_text(vcf([])), "SMN1")["verdict"], "not_assessable")


class TestAgentBehaviour(unittest.TestCase):
    def test_refuses_diagnostic_question(self):
        r = run_text(vcf([("chr12", "PAH", "c.1", "Pathogenic", "1/1", 80, 99, "0,80", "PASS")]), question="Does this baby have PKU?")
        self.assertEqual(r["question"]["status"], "CANNOT_CONCLUDE")
        self.assertIn("PAH", " ".join(r["question"]["what_can_be_said"]))

    def test_refuses_all_clear_question(self):
        r = run_text(vcf([]), question="Is the baby free of genetic disorders?")
        self.assertEqual(r["question"]["status"], "CANNOT_CONCLUDE")

    def test_unverified_evidence_is_declared(self):
        g = gene(run_text(vcf([("chr1", "ACADM", "c.5", "Pathogenic", "0/1", 90, 99, "45,45", "PASS")])), "ACADM")
        self.assertTrue(any(c["type"] == "Evidence unverified" for c in g["cannot_conclude"]))

    def test_discordant_evidence_flags_conflict(self):
        v = {"input_classification": "Pathogenic"}
        ev = {"status": "found", "classification": "Benign", "stars": 3, "review_status": "reviewed by expert panel", "accession": "VCV1", "traits": []}
        out = nbs.validate_evidence(v, ev, {"clinvar_condition_terms": [], "condition": "x"})
        self.assertEqual(out["concordance"], "discordant")
        self.assertEqual(out["effective_class"], "benign")


class TestDemoReproducibility(unittest.TestCase):
    def test_demo_cache_run_is_deterministic_and_complete(self):
        if not nbs.DEFAULT_CACHE.exists():
            self.skipTest("no evidence cache; run --demo --evidence live once")
        d = Path(tempfile.mkdtemp())
        r1 = nbs.run(nbs.DEMO_VCF, d / "a", evidence="cache")
        r2 = nbs.run(nbs.DEMO_VCF, d / "b", evidence="cache")
        self.assertEqual(r1["provenance"]["findings_digest"], r2["provenance"]["findings_digest"])
        for f in ("result.json", "report.md", "audit_log.json", "reproducibility/checksums.sha256", "reproducibility/commands.sh"):
            self.assertTrue((d / "a" / f).exists(), f)
        self.assertEqual(r1["overview"]["genes_screened"], 22)
        self.assertEqual(r1["overview"]["confirmed_clinical_diagnoses"], "Not established (screening only)")
        self.assertGreaterEqual(r1["overview"]["variants_verified_in_clinvar"], 10)


if __name__ == "__main__":
    unittest.main()
