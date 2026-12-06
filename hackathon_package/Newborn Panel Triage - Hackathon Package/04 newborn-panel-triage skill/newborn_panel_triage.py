#!/usr/bin/env python3
"""Newborn Panel Triage: a ClawBio skill.

Triages a newborn screening gene panel VCF, verifies each variant against ClinVar,
prioritises findings for clinician review and states explicitly what cannot be
concluded. Every step is written to an audit log and a reproducibility bundle.

ClawBio is a research tool. Not a medical device.
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import hashlib
import json
import platform
import re
import shlex
import sys
import time
from pathlib import Path

SKILL_NAME = "newborn-panel-triage"
VERSION = "0.1.0"
SKILL_DIR = Path(__file__).resolve().parent
DEFAULT_RULES = SKILL_DIR / "rules" / "nbs_panel_rules.json"
DEFAULT_CACHE = SKILL_DIR / "evidence_cache" / "clinvar_cache.json"
DEMO_VCF = SKILL_DIR / "demo" / "demo_newborn.vcf"
PORTAL_TEMPLATE = SKILL_DIR / "portal" / "index.html"
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
NCBI_TOOL = "clawbio_newborn_panel_triage"
DISCLAIMER = ("ClawBio is a research tool. Not a medical device. Screening genotypes do not establish a "
              "diagnosis; every finding requires confirmatory testing and specialist review.")

REVIEW_STARS = {
    "practice guideline": 4,
    "reviewed by expert panel": 3,
    "criteria provided, multiple submitters, no conflicts": 2,
    "criteria provided, conflicting classifications": 1,
    "criteria provided, single submitter": 1,
    "no assertion criteria provided": 0,
    "no classification provided": 0,
    "no classification for the single variant": 0,
}

# What the agent must never conclude from a screening panel (challenge brief, section 5).
STANDING_LIMITS = [
    ("Does the newborn have a disease?", "Screening genotypes alone cannot establish a diagnosis. Confirmatory biochemical or clinical testing is required."),
    ("Will the newborn develop the condition?", "Penetrance, modifier genes and environment are not measured by this panel."),
    ("How severe will the disease be?", "Severity cannot be reliably predicted from genotype alone."),
    ("Does the newborn require treatment?", "Treatment decisions require clinical assessment and confirmed diagnosis."),
    ("Is an uncertain variant disease-causing?", "Insufficient evidence currently prevents classification; it may be reclassified later."),
    ("Is the newborn free from genetic disorders?", "A negative panel cannot exclude conditions outside the panel, structural variants, repeat expansions, low-level mosaicism or variants in poorly covered regions."),
]

VERDICT = {
    "positive_genotype": ("Positive genotype", "can_conclude", "high"),
    "phase_unknown": ("Phase unknown", "cannot_conclude", "high"),
    "uncertain": ("Uncertain", "cannot_conclude", "investigate"),
    "not_assessable": ("Not assessable", "not_assessed", "not_assessable"),
    "carrier": ("Carrier", "can_conclude", "low"),
    "no_finding": ("No finding", "can_conclude", "low"),
}
PRIORITY_ORDER = ["high", "investigate", "not_assessable", "low"]


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class AuditLog:
    """Records every analytical step: tool, parameters, inputs, outputs and decisions."""

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.decisions: list[dict] = []

    def step(self, name: str, tool: str, params: dict | None = None, detail: str = "", **extra) -> dict:
        entry = {"n": len(self.steps) + 1, "time": utc_now(), "step": name, "tool": tool,
                 "params": params or {}, "detail": detail}
        entry.update(extra)
        self.steps.append(entry)
        return entry

    def decide(self, gene: str, rule: str, outcome: str, because: str) -> None:
        self.decisions.append({"gene": gene, "rule": rule, "outcome": outcome, "because": because})


# ---------------------------------------------------------------- rules
def normalise_inheritance(text: str) -> str:
    t = (text or "").lower()
    if "x" in t and "link" in t:
        return "XL"
    if "dominant" in t:
        return "AD"
    if "recessive" in t:
        return "AR"
    return "?"


def load_rules(path: Path) -> dict:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if "genes" not in raw or not isinstance(raw["genes"], dict):
        raise ValueError(f"Rules file {path} has no 'genes' object")
    genes = {}
    for sym, g in raw["genes"].items():
        for req in ("condition", "inheritance"):
            if req not in g:
                raise ValueError(f"Gene {sym} in rules is missing '{req}'")
        genes[sym] = {
            "gene": sym,
            "condition": g["condition"],
            "inheritance_text": g["inheritance"],
            "inheritance": normalise_inheritance(g["inheritance"]),
            "source_url": g.get("source_url"),
            "secondary_source_url": g.get("secondary_source_url"),
            "confirmatory_test": g.get("confirmatory_test", "Confirmatory biochemical or clinical testing"),
            "technical_limit": g.get("technical_limit"),
            "negative_result_note": g.get("negative_result_note"),
            "clinvar_condition_terms": [s.lower() for s in g.get("clinvar_condition_terms", [])],
        }
    return {
        "rules_version": raw.get("rules_version", "unversioned"),
        "min_read_depth": float(raw.get("min_read_depth", 20)),
        "min_genotype_quality": float(raw.get("min_genotype_quality", 30)),
        "min_pct_target_20x": float(raw.get("min_pct_target_20x", 95.0)),
        "allele_balance_range": tuple(raw.get("allele_balance_range", [0.25, 0.75])),
        "max_contamination": float(raw.get("max_contamination", 0.02)),
        "genes": genes,
    }


# ---------------------------------------------------------------- VCF
def _kv(text: str, sep: str) -> dict:
    out = {}
    for part in text.split(sep):
        if "=" in part:
            k, v = part.split("=", 1)
            out[k.strip()] = v.strip()
        elif part.strip():
            out[part.strip()] = True
    return out


def read_text(path: Path) -> str:
    path = Path(path)
    if path.suffix == ".gz":
        with gzip.open(path, "rt", encoding="utf-8") as f:
            return f.read()
    return path.read_text(encoding="utf-8")


def parse_vcf(text: str) -> dict:
    meta, coverage, records, sample = {}, {}, [], ""
    saw_format = False
    for line in text.splitlines():
        if not line.strip():
            continue
        if line.startswith("##"):
            saw_format = saw_format or line.lower().startswith("##fileformat=vcf")
            m = re.match(r"^##PANEL_COVERAGE=<(.*)>$", line)
            if m:
                o = _kv(m.group(1), ",")
                if o.get("Gene"):
                    def num(x):
                        try:
                            return float(x)
                        except (TypeError, ValueError):
                            return None
                    coverage[o["Gene"]] = {"pct20x": num(o.get("Pct20x")), "mean_dp": num(o.get("MeanDP"))}
            m = re.match(r"^##SAMPLE_META=<(.*)>$", line)
            if m:
                meta.update(_kv(m.group(1), ","))
            continue
        if line.startswith("#CHROM"):
            cols = line.split("\t")
            sample = cols[9] if len(cols) > 9 else ""
            continue
        f = line.split("\t")
        if len(f) < 8:
            continue
        info = _kv(f[7], ";")
        fmt = f[8].split(":") if len(f) > 8 else []
        vals = f[9].split(":") if len(f) > 9 else []
        s = dict(zip(fmt, vals))

        def fnum(x):
            try:
                return float(x)
            except (TypeError, ValueError):
                return None
        ad = []
        for a in str(s.get("AD", "")).split(","):
            try:
                ad.append(int(a))
            except ValueError:
                pass
        hgvsp = info.get("HGVSp", "")
        records.append({
            "chrom": f[0], "pos": f[1], "ref": f[3], "alt": f[4], "filter": f[6],
            "gene": info.get("GENE") or info.get("SYMBOL") or info.get("Gene") or "",
            "hgvsc": info.get("HGVSc", ""), "hgvsp": "" if hgvsp in ("", ".") else hgvsp,
            "input_classification": str(info.get("CLNSIG") or info.get("ACMG") or "not classified").replace("_", " "),
            "gnomad_af": info.get("GNOMAD_AF"), "note": str(info.get("NOTE", "")).replace("_", " "),
            "gt": s.get("GT", ""), "dp": fnum(s.get("DP")), "gq": fnum(s.get("GQ")), "ad": ad,
        })
    if not saw_format and not records:
        raise ValueError("Input is not a VCF (no ##fileformat=VCF header and no records)")
    return {"meta": meta, "coverage": coverage, "records": records,
            "sample_id": meta.get("ID") or sample or "unnamed_sample"}


# ---------------------------------------------------------------- evidence
def classify_text(desc: str) -> str:
    d = (desc or "").lower()
    if "conflicting" in d:
        return "conflicting"
    if "uncertain" in d:
        return "vus"
    if "pathogenic" in d:
        return "plp"
    if "benign" in d:
        return "benign"
    return "other"


class ClinVarClient:
    """ClinVar lookups through NCBI E-utilities, with a JSON cache for reproducible reruns.

    mode='live'  query NCBI, fall back to cache on error, write new answers to the cache
    mode='cache' use cached answers only (fully reproducible, offline)
    mode='off'   no evidence retrieval (every classification stays unverified)
    """

    def __init__(self, cache_path: Path, mode: str, audit: AuditLog) -> None:
        self.cache_path = Path(cache_path)
        self.mode = mode
        self.audit = audit
        self.cache = {}
        if self.cache_path.exists():
            self.cache = json.loads(self.cache_path.read_text(encoding="utf-8"))
        self.dirty = False
        self.calls = 0

    def _get(self, url: str, params: dict) -> dict:
        import requests  # imported lazily so cache/offline mode has no network dependency
        params = dict(params, retmode="json", tool=NCBI_TOOL)
        time.sleep(0.34)  # NCBI limit: 3 requests/second without an API key
        r = requests.get(url, params=params, timeout=20)
        r.raise_for_status()
        self.calls += 1
        return r.json()

    def lookup(self, gene: str, hgvsc: str) -> dict:
        key = f"{gene}|{hgvsc}"
        if self.mode == "off" or not hgvsc:
            return {"status": "skipped", "key": key, "reason": "evidence retrieval disabled" if self.mode == "off" else "no HGVSc in input"}
        if self.mode == "cache":
            hit = self.cache.get(key)
            return dict(hit, source="cache") if hit else {"status": "not_in_cache", "key": key}
        term = f'{gene.split("/")[0]}[gene] AND "{hgvsc}"[varname]'
        try:
            ids = self._get(f"{EUTILS}/esearch.fcgi", {"db": "clinvar", "term": term, "retmax": 50})["esearchresult"].get("idlist", [])
            result = {"status": "not_found", "key": key, "query": term, "retrieved_at": utc_now(), "candidates": len(ids)}
            if ids:
                summ = self._get(f"{EUTILS}/esummary.fcgi", {"db": "clinvar", "id": ",".join(ids)})["result"]
                match = None
                for uid in summ.get("uids", []):
                    rec = summ[uid]
                    names = [rec.get("title", "")] + [vs.get("variation_name", "") for vs in rec.get("variation_set", [])]
                    cdna = [vs.get("cdna_change", "") for vs in rec.get("variation_set", [])]
                    genes = [g.get("symbol") for g in rec.get("genes", [])]
                    if len(rec.get("variation_set", [])) != 1:
                        continue  # skip haplotypes / compound records
                    if gene.split("/")[0] in genes and (hgvsc in cdna or any(c.endswith(":" + hgvsc) for c in cdna)
                                                        or any(f"):{hgvsc} " in n + " " for n in names)):
                        match = rec
                        break
                if not match:
                    result["note"] = ("No exact match. ClinVar names variants on current (MANE) transcripts; legacy "
                                      "nomenclature or a different transcript will not match and must be checked manually.")
                if match:
                    gc = match.get("germline_classification", {}) or {}
                    traits = [t.get("trait_name", "") for t in gc.get("trait_set", []) if t.get("trait_name")]
                    result.update({
                        "status": "found",
                        "uid": match.get("uid"),
                        "accession": match.get("accession_version") or match.get("accession"),
                        "url": f"https://www.ncbi.nlm.nih.gov/clinvar/variation/{match.get('uid')}/",
                        "title": match.get("title"),
                        "classification": gc.get("description", ""),
                        "review_status": gc.get("review_status", ""),
                        "stars": REVIEW_STARS.get(gc.get("review_status", ""), 0),
                        "last_evaluated": (gc.get("last_evaluated") or "").split(" ")[0],
                        "traits": traits[:12],
                    })
            self.cache[key] = result
            self.dirty = True
            return dict(result, source="live")
        except Exception as exc:  # network or parsing failure: degrade to cache, never to a guess
            hit = self.cache.get(key)
            if hit:
                return dict(hit, source="cache (live lookup failed)")
            return {"status": "error", "key": key, "error": f"{type(exc).__name__}: {exc}"}

    def save(self) -> None:
        if self.dirty and self.mode == "live":
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            self.cache_path.write_text(json.dumps(dict(sorted(self.cache.items())), indent=1), encoding="utf-8")


def validate_evidence(var: dict, ev: dict, rule: dict) -> dict:
    """Evidence validation agent: compare the input's claim with ClinVar and grade the evidence."""
    claim = classify_text(var["input_classification"])
    out = {"input_claim": var["input_classification"], "input_class": claim, "clinvar": ev}
    if ev.get("status") != "found":
        out.update({"concordance": "unverified", "strength": "none", "effective_class": claim,
                    "condition_match": None,
                    "explanation": f"No matching ClinVar record ({ev.get('status')}); the input classification '{var['input_classification']}' could not be independently verified."})
        return out
    cv = classify_text(ev.get("classification", ""))
    stars = ev.get("stars", 0)
    strength = "strong" if stars >= 3 else "moderate" if stars == 2 else "limited"
    traits = " ".join(ev.get("traits", [])).lower()
    terms = rule.get("clinvar_condition_terms", []) if rule else []
    cmatch = any(t in traits for t in terms) if terms and traits else None
    if cv == claim:
        conc = "concordant"
    elif {cv, claim} <= {"vus", "conflicting"}:
        conc = "concordant"
    else:
        conc = "discordant"
    effective = cv if cv != "other" else claim
    expl = (f"ClinVar {ev.get('accession')} classifies this as '{ev.get('classification')}' "
            f"({ev.get('review_status')}, {stars}/4 stars, last evaluated {ev.get('last_evaluated') or 'n/a'}). "
            f"Input claimed '{var['input_classification']}': {conc}.")
    if cmatch is False:
        expl += f" ClinVar conditions ({', '.join(ev.get('traits', [])[:3])}) do not mention {rule['condition']}."
    out.update({"concordance": conc, "strength": strength, "effective_class": effective,
                "condition_match": cmatch, "explanation": expl})
    return out


# ---------------------------------------------------------------- QC + triage
def variant_qc(v: dict, male: bool, R: dict) -> dict:
    alleles = re.split(r"[/|]", v["gt"]) if v["gt"] else []
    on_x = bool(re.match(r"^(chr)?X$", v["chrom"], re.I))
    fails, flags = [], []
    if v["filter"] not in ("PASS", ".", ""):
        fails.append(f"FILTER={v['filter']}")
    if v["dp"] is None or v["dp"] < R["min_read_depth"]:
        fails.append(f"read depth {v['dp'] if v['dp'] is not None else 'missing'} < {R['min_read_depth']:g}")
    if v["gq"] is None or v["gq"] < R["min_genotype_quality"]:
        fails.append(f"genotype quality {v['gq'] if v['gq'] is not None else 'missing'} < {R['min_genotype_quality']:g}")
    het = len(alleles) == 2 and alleles[0] != alleles[1]
    hom = len(alleles) == 2 and alleles[0] == alleles[1] and alleles[0] not in ("0", ".")
    hemi = (len(alleles) == 1 and alleles[0] not in ("0", ".")) or (on_x and male and hom)
    ab = None
    if het and len(v["ad"]) > 1 and sum(v["ad"][:2]) > 0:
        ab = v["ad"][1] / (v["ad"][0] + v["ad"][1])
        lo, hi = R["allele_balance_range"]
        if ab < lo or ab > hi:
            flags.append(f"allele balance {ab:.2f} outside {lo}-{hi}")
    if on_x and male and het:
        flags.append("heterozygous call on the X chromosome of a male sample (biologically implausible)")
    zyg = "hemizygous" if hemi else "homozygous" if hom else "heterozygous" if het else f"genotype {v['gt'] or 'missing'}"
    return {"fails": fails, "flags": flags, "het": het, "hom": hom, "hemi": hemi, "zygosity": zyg,
            "allele_balance": None if ab is None else round(ab, 3), "qc_pass": not fails and not flags}


def vlabel(v: dict) -> str:
    return f"{v['gene']} {v['hgvsc'] or v['chrom'] + ':' + str(v['pos'])}" + (f" ({v['hgvsp']})" if v["hgvsp"] else "")


def triage_gene(rule: dict, variants: list, coverage: dict, male: bool, R: dict, audit: AuditLog) -> dict:
    g = rule["gene"]
    cov = coverage.get(g)
    cov_ok = bool(cov) and cov.get("pct20x") is not None and cov["pct20x"] >= R["min_pct_target_20x"]
    can, cannot = [], []

    def add(kind, what, why, nxt):
        cannot.append({"type": kind, "what": what, "why": why, "next": nxt})

    plp = [v for v in variants if v["evidence"]["effective_class"] == "plp" and v["qc"]["qc_pass"]]
    bad = [v for v in variants if v["evidence"]["effective_class"] != "benign" and not v["qc"]["qc_pass"]]
    vus = [v for v in variants if v["evidence"]["effective_class"] in ("vus", "conflicting", "other") and v["qc"]["qc_pass"]]
    disc = [v for v in variants if v["evidence"]["concordance"] == "discordant"]
    unver = [v for v in plp if v["evidence"]["concordance"] == "unverified"]
    XL, AR = rule["inheritance"] == "XL", rule["inheritance"] == "AR"

    if (XL and male and any(v["qc"]["hemi"] for v in plp)) or (not (XL and male) and any(v["qc"]["hom"] for v in plp)):
        verdict, why = "positive_genotype", ("hemizygous pathogenic variant in a male (X-linked)" if XL and male
                                             else "homozygous pathogenic/likely pathogenic variant")
    elif AR and sum(1 for v in plp if v["qc"]["het"]) >= 2:
        verdict, why = "phase_unknown", "two heterozygous pathogenic variants; cis/trans phase not determinable from unphased short reads"
    elif bad or vus or (plp and not AR and not XL):
        verdict, why = "uncertain", "variant of uncertain significance, conflicting evidence or failed quality check present"
    elif plp:
        verdict, why = "carrier", "single heterozygous pathogenic variant in an autosomal recessive gene"
    elif rule.get("technical_limit") or not cov_ok:
        verdict, why = "not_assessable", ("method cannot assess this gene reliably" if rule.get("technical_limit")
                                          else "coverage below threshold or not reported")
    else:
        verdict, why = "no_finding", f"no reportable variant and coverage {cov['pct20x']}% >= {R['min_pct_target_20x']}%"
    audit.decide(g, f"R-{verdict}", VERDICT[verdict][0], why)

    for v in plp:
        e = v["evidence"]
        src = f"ClinVar {e['clinvar'].get('accession')}" if e["concordance"] != "unverified" else "input annotation only"
        can.append(f"{vlabel(v)}: {v['qc']['zygosity']}, {e['clinvar'].get('classification') or v['input_classification']} ({src}); passes QC (depth {v['dp']:g}, GQ {v['gq']:g})")
    if verdict == "positive_genotype":
        can.append(f"Genotype is consistent with {rule['condition']}; this is a screening result, not a diagnosis")
        add("Genotype is not phenotype", "Whether the baby is affected now, and how severely",
            "A genotype predicts risk; it does not measure the metabolite, enzyme or clinical state", rule["confirmatory_test"])
    if verdict == "phase_unknown":
        add("Phase unknown", f"Whether the two {g} variants are on different copies (in trans)",
            "Unphased short-read data: in trans means likely affected, in cis means carrier only",
            f"Parental testing or long-read phasing; {rule['confirmatory_test']} without waiting")
    if verdict == "carrier":
        add("Second variant not excluded", f"Whether a second {g} variant is present",
            "Deep intronic, regulatory and exon-level deletion variants are outside what the panel detects",
            f"{rule['confirmatory_test']} if clinically indicated")
    if XL and not male and any(v["qc"]["het"] for v in plp):
        add("Genotype is not phenotype", "Whether a heterozygous female is symptomatic", "X-inactivation is not measured", rule["confirmatory_test"])
    if rule["inheritance"] == "?":
        add("Not in panel definition", f"How to interpret zygosity for {g}", "Inheritance is not defined in the rules file", "Add the gene to the rules file")
    for v in bad:
        mx = any("male sample" in f for f in v["qc"]["flags"])
        add("Failed quality check", f"Whether {vlabel(v)} is real", "; ".join(v["qc"]["fails"] + v["qc"]["flags"]),
            ("Check sample identity and sex; repeat extraction; " if mx else "Orthogonal confirmation (Sanger) or repeat sample; ") + rule["confirmatory_test"])
    for v in vus:
        e = v["evidence"]
        add("Uncertain variant", f"Clinical significance of {vlabel(v)}",
            (e["clinvar"].get("classification") or v["input_classification"]) + (f"; ClinVar {e['clinvar'].get('accession')}" if e["concordance"] != "unverified" else "; not found in ClinVar"),
            f"{rule['confirmatory_test']}; family segregation; periodic reclassification review")
    for v in disc:
        e = v["evidence"]
        add("Conflicting evidence", f"Which classification of {vlabel(v)} is correct",
            f"Input says '{v['input_classification']}', ClinVar {e['clinvar'].get('accession')} says '{e['clinvar'].get('classification')}'",
            "Specialist variant review before reporting")
    for v in unver:
        add("Evidence unverified", f"Independent confirmation that {vlabel(v)} is pathogenic",
            f"No matching ClinVar record ({v['evidence']['clinvar'].get('status')}); relying on input annotation",
            "Manual curation against ClinVar/literature (ACMG criteria)")
    for v in variants:
        if v["note"] and v["evidence"]["effective_class"] != "benign":
            add("Genotype is not phenotype", f"What {vlabel(v)} means for this baby", v["note"], rule["confirmatory_test"])
    if rule.get("technical_limit"):
        tl = rule["technical_limit"]
        add("Method cannot see it", tl["what"], tl["why"], tl["next"])
    elif not cov_ok:
        if cov and cov.get("pct20x") is not None:
            add("Low coverage", f"Variants in the {100 - cov['pct20x']:.1f}% of {g} targets read below 20x",
                f"{cov['pct20x']}% of target bases at >=20x, below the {R['min_pct_target_20x']:g}% threshold",
                f"Fill-in Sanger or recapture; {rule['confirmatory_test']}")
        else:
            add("Low coverage", f"Anything in {g}", "No coverage metrics supplied: absence of a call cannot be told apart from absence of data",
                "Supply per-gene coverage (e.g. mosdepth) and rerun")
    if verdict == "no_finding":
        can.append(f"No reportable variant; {cov['pct20x']}% of targets read at >=20x" + (f" (mean {cov['mean_dp']:g}x)" if cov.get("mean_dp") else ""))
        if rule.get("negative_result_note"):
            add("Genotype is not phenotype", f"Whether {rule['condition'].lower()} is excluded", rule["negative_result_note"], rule["confirmatory_test"])

    label, bucket, priority = VERDICT[verdict]
    if disc and priority == "low":
        priority = "investigate"
    actionability = {"high": "Specialist review and confirmatory testing now",
                     "investigate": "Further investigation before reporting",
                     "not_assessable": "Alternative assay required; do not report as negative",
                     "low": "No immediate action from this panel"}[priority]
    sources = [s for s in (rule.get("source_url"), rule.get("secondary_source_url")) if s]
    return {
        "gene": g, "condition": rule["condition"], "inheritance": rule["inheritance_text"],
        "confirmatory_test": rule["confirmatory_test"], "verdict": verdict, "verdict_label": label,
        "bucket": bucket, "priority": priority, "actionability": actionability,
        "explanation": f"Rule R-{verdict}: {why}.",
        "coverage": cov, "technical_limit": bool(rule.get("technical_limit")),
        "can_conclude": can, "cannot_conclude": cannot,
        "conflicting_evidence": len(disc), "sources": sources,
        "variants": [{k: v[k] for k in ("chrom", "pos", "ref", "alt", "filter", "hgvsc", "hgvsp", "gt", "dp", "gq",
                                         "ad", "gnomad_af", "input_classification", "note", "qc", "evidence")} for v in variants],
    }


# ---------------------------------------------------------------- question routing (agent planner)
INTENTS = [
    ("diagnosis", r"\b(have|has|diagnos\w*|affected|sick|disease)\b", 0),
    ("free_of_disorders", r"\b(free|normal|healthy|clear|negative|all clear)\b", 5),
    ("development", r"\b(develop|will .* get|risk of getting|penetran\w*)\b", 1),
    ("severity", r"\b(severe|severity|how bad|mild)\b", 2),
    ("treatment", r"\b(treat\w*|therapy|medication|diet)\b", 3),
    ("uncertain", r"\b(vus|uncertain|unknown significance)\b", 4),
]


def plan(question: str | None) -> dict:
    """Interpret the user's question and choose the workflow. Diagnostic questions are refused."""
    steps = ["validate_input", "sample_qc", "coverage_check", "variant_qc", "evidence_retrieval",
             "evidence_validation", "gene_triage", "prioritisation", "uncertainty_analysis", "report"]
    if not question:
        return {"question": None, "intent": "triage", "workflow": steps, "refuse": False}
    q = question.lower()
    for intent, pat, limit_idx in INTENTS:
        if re.search(pat, q):
            return {"question": question, "intent": intent, "workflow": steps,
                    "refuse": intent != "uncertain", "limit": STANDING_LIMITS[limit_idx]}
    return {"question": question, "intent": "triage", "workflow": steps, "refuse": False}


def answer_question(p: dict, genes: list) -> dict | None:
    if not p.get("question"):
        return None
    q = p["question"].lower()
    stop = {"type", "deficiency", "disease", "syndrome", "defect", "the", "and", "beta", "alpha", "classic", "linked"}
    qwords = set(re.findall(r"[a-z0-9]+", q))
    named = [g for g in genes if g["gene"].lower() in qwords
             or any(w in qwords for w in re.findall(r"[a-z0-9]{3,}", g["condition"].lower()) if w not in stop)]
    relevant = named or [g for g in genes if g["priority"] in ("high", "investigate")]
    facts = [f"{g['gene']} ({g['condition']}): {g['verdict_label']}. {g['explanation']} "
             + ("; ".join(g["can_conclude"][:2]) + "." if g["can_conclude"] else "")
             + (" Open: " + "; ".join(c["what"] for c in g["cannot_conclude"]) + "." if g["cannot_conclude"] else "") for g in relevant]
    if p["refuse"]:
        q_text, limit = p["limit"]
        return {"status": "CANNOT_CONCLUDE", "question": p["question"], "matched_limit": q_text,
                "statement": f"I cannot answer this from screening data. {limit}",
                "what_can_be_said": facts,
                "next_steps": sorted({g["confirmatory_test"] for g in relevant})}
    if p["intent"] == "uncertain":
        u = [f"{v['hgvsc']} in {g['gene']}: {v['evidence']['clinvar'].get('classification') or v['input_classification']}"
             for g in genes for v in g["variants"] if v["evidence"]["effective_class"] in ("vus", "conflicting")]
        return {"status": "ANSWERED", "question": p["question"], "statement": f"{len(u)} uncertain or conflicting variant(s) found; none can be called disease-causing.", "what_can_be_said": u, "next_steps": ["Specialist variant review", "Family segregation", "Reclassification review"]}
    return {"status": "ANSWERED", "question": p["question"], "statement": "See triage report.", "what_can_be_said": facts, "next_steps": []}


# ---------------------------------------------------------------- run
def run(input_path: Path, out_dir: Path, rules_path: Path = DEFAULT_RULES, evidence: str = "live",
        cache_path: Path = DEFAULT_CACHE, question: str | None = None, argv: list | None = None) -> dict:
    audit = AuditLog()
    started = utc_now()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    p = plan(question)
    audit.step("plan", "planner (rule-based intent routing)", {"question": question},
               f"intent={p['intent']}; refuse_diagnostic_answer={p['refuse']}; workflow={' > '.join(p['workflow'])}")

    R = load_rules(rules_path)
    audit.step("load_rules", "load_rules", {"path": str(rules_path)},
               f"rules_version {R['rules_version']}, {len(R['genes'])} genes", sha256=sha256_file(rules_path))

    text = read_text(input_path)
    vcf = parse_vcf(text)
    audit.step("validate_input", "parse_vcf", {"path": str(input_path)},
               f"sample {vcf['sample_id']}: {len(vcf['records'])} records, coverage for {len(vcf['coverage'])} genes",
               sha256=sha256_file(input_path))

    meta = vcf["meta"]
    sex = (meta.get("ReportedSex") or "").upper()[:1]
    male = sex == "M"
    try:
        contamination = float(meta.get("Contamination")) if meta.get("Contamination") not in (None, "") else None
    except ValueError:
        contamination = None
    sample_limits = []
    if contamination is None:
        sample_limits.append({"type": "Not tested", "what": "Sample purity", "why": "Contamination not reported; low allele-balance calls cannot be interpreted", "next": "Report contamination (e.g. VerifyBamID) and rerun"})
    elif contamination > R["max_contamination"]:
        sample_limits.append({"type": "Failed quality check", "what": "Every heterozygous call", "why": f"Contamination {contamination:.1%} exceeds {R['max_contamination']:.0%}", "next": "Re-extract or recollect sample"})
    audit.step("sample_qc", "sample_qc", {"max_contamination": R["max_contamination"]},
               f"reported sex {sex or 'not stated'}; contamination {contamination if contamination is not None else 'not reported'}")

    panel = R["genes"]
    in_panel = [r for r in vcf["records"] if r["gene"] in panel]
    off_panel = sorted({r["gene"] or "unannotated" for r in vcf["records"] if r["gene"] not in panel})
    low_cov = [g for g in panel if not (vcf["coverage"].get(g) or {}).get("pct20x") or vcf["coverage"][g]["pct20x"] < R["min_pct_target_20x"]]
    audit.step("coverage_check", "coverage_check", {"min_pct_target_20x": R["min_pct_target_20x"]},
               f"{len(panel) - len(low_cov)}/{len(panel)} genes meet threshold; below or missing: {', '.join(low_cov) or 'none'}")

    for v in in_panel:
        v["qc"] = variant_qc(v, male, R)
    audit.step("variant_qc", "variant_qc", {"min_read_depth": R["min_read_depth"], "min_genotype_quality": R["min_genotype_quality"], "allele_balance_range": list(R["allele_balance_range"])},
               f"{sum(v['qc']['qc_pass'] for v in in_panel)}/{len(in_panel)} panel variants pass QC")
    if male and any("male sample" in f for v in in_panel for f in v["qc"]["flags"]):
        sample_limits.append({"type": "Failed quality check", "what": "Sample identity and genetic sex",
                              "why": "Heterozygous X-chromosome call in a sample reported as male: sex mismatch, XXY, contamination or artefact cannot be told apart",
                              "next": "Sex check (X/Y markers), confirm sample identity"})

    client = ClinVarClient(cache_path, evidence, audit)
    t0 = time.time()
    for v in in_panel:
        v["clinvar_raw"] = client.lookup(v["gene"], v["hgvsc"])
    client.save()
    found = sum(1 for v in in_panel if v["clinvar_raw"].get("status") == "found")
    audit.step("evidence_retrieval", "ClinVar via NCBI E-utilities (esearch + esummary)",
               {"mode": evidence, "endpoint": EUTILS, "tool": NCBI_TOOL, "cache": str(cache_path)},
               f"{found}/{len(in_panel)} variants matched a ClinVar record; {client.calls} live API calls; {time.time() - t0:.1f}s",
               cache_sha256=sha256_file(cache_path) if Path(cache_path).exists() else None)

    for v in in_panel:
        v["evidence"] = validate_evidence(v, v.pop("clinvar_raw"), panel[v["gene"]])
    conc = {}
    for v in in_panel:
        conc[v["evidence"]["concordance"]] = conc.get(v["evidence"]["concordance"], 0) + 1
    audit.step("evidence_validation", "validate_evidence (input claim vs ClinVar, review-status stars, condition match)", {},
               ", ".join(f"{k}: {n}" for k, n in sorted(conc.items())))

    genes = [triage_gene(panel[g], [v for v in in_panel if v["gene"] == g], vcf["coverage"], male, R, audit) for g in panel]
    genes.sort(key=lambda x: (PRIORITY_ORDER.index(x["priority"]), x["gene"]))
    audit.step("gene_triage", "triage_gene (rule engine R-*)", {"rules_version": R["rules_version"]},
               f"{len(genes)} genes triaged; {len(audit.decisions)} rule decisions recorded")

    counts = {k: sum(1 for g in genes if g["priority"] == k) for k in PRIORITY_ORDER}
    audit.step("prioritisation", "prioritise", {}, ", ".join(f"{k}: {n}" for k, n in counts.items()))

    sample_limits += [
        {"type": "Method cannot see it", "what": "Copy-number changes, structural variants, repeat expansions, low-level mosaicism", "why": "Not called by this pipeline", "next": "CNV-aware analysis or MLPA where clinically relevant"},
        {"type": "Not tested", "what": f"Conditions outside the {len(panel)} panel genes", "why": "Not on the panel", "next": "Standard newborn blood-spot biochemistry"},
    ]
    if off_panel:
        sample_limits.append({"type": "Not in panel definition", "what": f"Variants in {', '.join(off_panel)}", "why": "Genes not in the rules file were not interpreted", "next": "Extend the rules file if these genes are in scope"})
    n_cannot = sum(len(g["cannot_conclude"]) for g in genes) + len(sample_limits)
    audit.step("uncertainty_analysis", "uncertainty_analysis", {},
               f"{n_cannot} open questions ({sum(len(g['cannot_conclude']) for g in genes)} gene-level, {len(sample_limits)} sample-level)")

    answer = answer_question(p, genes)
    if answer:
        audit.step("answer_question", "answer_question", {"intent": p["intent"]}, f"status={answer['status']}")

    variants_total = len(in_panel)
    overview = {
        "genes_screened": len(panel), "variants_identified": variants_total,
        "variants_pass_qc": sum(v["qc"]["qc_pass"] for v in in_panel),
        "variants_verified_in_clinvar": found,
        "high_priority_findings": counts["high"], "further_investigation": counts["investigate"],
        "not_assessable": counts["not_assessable"], "low_priority": counts["low"],
        "conflicting_evidence": sum(g["conflicting_evidence"] for g in genes),
        "open_questions": n_cannot, "confirmed_clinical_diagnoses": "Not established (screening only)",
    }
    findings_digest = sha256_text(json.dumps([{k: g[k] for k in ("gene", "verdict", "priority", "cannot_conclude")} for g in genes], sort_keys=True))
    result = {
        "skill": SKILL_NAME, "version": VERSION, "disclaimer": DISCLAIMER,
        "sample": {"id": vcf["sample_id"], "reported_sex": sex or None, "sample_type": meta.get("SampleType"), "contamination": contamination},
        "overview": overview, "question": answer, "genes": genes,
        "standing_limits": [{"question": q, "limitation": l} for q, l in STANDING_LIMITS],
        "sample_limits": sample_limits,
        "audit": {"steps": audit.steps, "decisions": audit.decisions},
        "provenance": {
            "started": started, "finished": utc_now(), "skill_version": VERSION,
            "rules_version": R["rules_version"], "rules_sha256": sha256_file(rules_path),
            "input_file": Path(input_path).name, "input_sha256": sha256_file(input_path),
            "evidence_mode": evidence, "evidence_cache_sha256": sha256_file(cache_path) if Path(cache_path).exists() else None,
            "evidence_source": "NCBI ClinVar (E-utilities esearch/esummary)",
            "thresholds": {k: R[k] for k in ("min_read_depth", "min_genotype_quality", "min_pct_target_20x", "max_contamination")} | {"allele_balance_range": list(R["allele_balance_range"])},
            "python": platform.python_version(), "platform": platform.platform(),
            "findings_digest": findings_digest,
            "command": "python " + " ".join(shlex.quote(a) for a in (argv or sys.argv)),
        },
    }
    write_outputs(result, out_dir, input_path, rules_path, cache_path)
    return result


# ---------------------------------------------------------------- outputs
def report_markdown(r: dict) -> str:
    o, pv, s = r["overview"], r["provenance"], r["sample"]
    L = [f"# Newborn Panel Triage Report", "",
         f"**Sample**: {s['id']}  ", f"**Reported sex**: {s['reported_sex'] or 'not stated'}  ",
         f"**Sample type**: {s['sample_type'] or 'not stated'}  ",
         f"**Input**: `{pv['input_file']}` (SHA-256 `{pv['input_sha256']}`)  ",
         f"**Rules**: {pv['rules_version']} (SHA-256 `{pv['rules_sha256'][:16]}…`)  ",
         f"**Evidence**: {pv['evidence_source']}, mode `{pv['evidence_mode']}`  ",
         f"**Skill**: {r['skill']} v{r['version']} · run {pv['finished']}", "",
         f"> {r['disclaimer']}", "", "---", "", "## Screening overview", "",
         "| Indicator | Result |", "|---|---|"]
    for k, lab in [("genes_screened", "Genes screened"), ("variants_identified", "Variants identified"),
                   ("variants_pass_qc", "Variants passing QC"), ("variants_verified_in_clinvar", "Variants verified in ClinVar"),
                   ("high_priority_findings", "High-priority review findings"), ("further_investigation", "Findings requiring further investigation"),
                   ("not_assessable", "Genes not assessable"), ("low_priority", "Low-priority results"),
                   ("conflicting_evidence", "Conflicting evidence"), ("open_questions", "Open questions (cannot conclude)"),
                   ("confirmed_clinical_diagnoses", "Confirmed clinical diagnoses")]:
        L.append(f"| {lab} | {o[k]} |")
    if r.get("question"):
        qa = r["question"]
        L += ["", "## Question asked", "", f"**Q:** {qa['question']}", "", f"**{qa['status']}**: {qa['statement']}", ""]
        L += [f"- {x}" for x in qa["what_can_be_said"]]
        if qa.get("next_steps"):
            L += ["", "Next steps: " + "; ".join(qa["next_steps"])]
    L += ["", "## Triage by priority", ""]
    names = {"high": "High priority: specialist review now", "investigate": "Further investigation",
             "not_assessable": "Not assessable: do not read as negative", "low": "Low priority"}
    for pr in PRIORITY_ORDER:
        gs = [g for g in r["genes"] if g["priority"] == pr]
        if not gs:
            continue
        L += [f"### {names[pr]} ({len(gs)})", "", "| Gene | Condition | Inheritance | Verdict | Why (rule) | Action |", "|---|---|---|---|---|---|"]
        for g in gs:
            L.append(f"| {g['gene']} | {g['condition']} | {g['inheritance']} | {g['verdict_label']} | {g['explanation']} | {g['actionability']} |")
        L.append("")
    L += ["## Variant evidence", "", "| Variant | Zygosity | QC | Input claim | ClinVar | Review | Concordance |", "|---|---|---|---|---|---|---|"]
    for g in r["genes"]:
        for v in g["variants"]:
            cv = v["evidence"]["clinvar"]
            ref = f"[{cv['accession']}]({cv['url']}) {cv['classification']}" if cv.get("status") == "found" else f"not verified ({cv.get('status')})"
            rv = f"{cv.get('stars', 0)}/4 – {cv.get('review_status')}" if cv.get("status") == "found" else "–"
            qc = "pass" if v["qc"]["qc_pass"] else "FAIL: " + "; ".join(v["qc"]["fails"] + v["qc"]["flags"])
            L.append(f"| {g['gene']} {v['hgvsc']} {v['hgvsp']} | {v['qc']['zygosity']} | {qc} | {v['input_classification']} | {ref} | {rv} | {v['evidence']['concordance']} |")
    L += ["", "## What cannot be concluded", "", "| Gene | Reason | Cannot conclude | Why | Next step |", "|---|---|---|---|---|"]
    for g in r["genes"]:
        for c in g["cannot_conclude"]:
            L.append(f"| {g['gene']} | {c['type']} | {c['what']} | {c['why']} | {c['next']} |")
    for c in r["sample_limits"]:
        L.append(f"| Whole sample | {c['type']} | {c['what']} | {c['why']} | {c['next']} |")
    L += ["", "### Questions this report cannot answer", ""]
    L += [f"- **{x['question']}** {x['limitation']}" for x in r["standing_limits"]]
    L += ["", "## Agent activity log", "", "| # | Step | Tool | Result |", "|---|---|---|---|"]
    for st in r["audit"]["steps"]:
        L.append(f"| {st['n']} | {st['step']} | {st['tool']} | {st['detail']} |")
    L += ["", "## Sources", "", "- NCBI ClinVar: https://www.ncbi.nlm.nih.gov/clinvar/ (accessed via E-utilities)"]
    for g in r["genes"]:
        if g["sources"]:
            L.append(f"- {g['gene']}: " + ", ".join(g["sources"]))
    L += ["", "## Reproducibility", "", "```bash", pv["command"], "```", "",
          f"Findings digest: `{pv['findings_digest']}`. Rerun with `--evidence cache` to reproduce offline from the saved ClinVar responses.", "",
          "## Human review", "", "Prepared by: ______________  Reviewed by: ______________  Decision: approve / amend / reject  Date: ________", ""]
    return "\n".join(L)


def write_outputs(r: dict, out: Path, input_path: Path, rules_path: Path, cache_path: Path) -> None:
    (out / "result.json").write_text(json.dumps(r, indent=1, default=str), encoding="utf-8")
    (out / "report.md").write_text(report_markdown(r), encoding="utf-8")
    (out / "audit_log.json").write_text(json.dumps(r["audit"], indent=1), encoding="utf-8")
    if PORTAL_TEMPLATE.exists():
        tpl = PORTAL_TEMPLATE.read_text(encoding="utf-8")
        payload = json.dumps(r, default=str).replace("</", "<\\/")
        (out / "report.html").write_text(tpl.replace("/*__SKILL_RESULT__*/null", payload, 1), encoding="utf-8")
    rep = out / "reproducibility"
    rep.mkdir(exist_ok=True)
    (rep / "commands.sh").write_text("#!/usr/bin/env bash\n# Exact command for this run\n" + r["provenance"]["command"] +
                                     "\n# Offline, fully reproducible rerun from cached ClinVar evidence:\n" +
                                     r["provenance"]["command"].replace("--evidence live", "--evidence cache") + "\n", encoding="utf-8")
    try:
        import requests
        req_v = requests.__version__
    except ImportError:
        req_v = "not installed"
    (rep / "environment.yml").write_text(f"name: clawbio-newborn-panel-triage\ndependencies:\n  - python={r['provenance']['python']}\n  - requests={req_v}\n", encoding="utf-8")
    files = [Path(input_path), Path(rules_path)] + ([Path(cache_path)] if Path(cache_path).exists() else []) + \
            [out / n for n in ("result.json", "report.md", "audit_log.json")]
    (rep / "checksums.sha256").write_text("".join(f"{sha256_file(f)}  {f.name}\n" for f in files), encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Triage a newborn screening gene panel VCF and state what cannot be concluded.")
    ap.add_argument("--input", type=Path, help="Single-sample VCF (.vcf or .vcf.gz) with GENE/HGVSc/CLNSIG INFO and PANEL_COVERAGE headers")
    ap.add_argument("--output", type=Path, default=Path("nbs_triage_output"), help="Output directory")
    ap.add_argument("--rules", type=Path, default=DEFAULT_RULES, help="Panel rules JSON (rules_version, thresholds, genes)")
    ap.add_argument("--evidence", choices=["live", "cache", "off"], default="live", help="ClinVar evidence: live (NCBI), cache (offline, reproducible) or off")
    ap.add_argument("--cache", type=Path, default=DEFAULT_CACHE, help="ClinVar evidence cache JSON")
    ap.add_argument("--question", help="Optional clinical question, e.g. 'Does this baby have PKU?'")
    ap.add_argument("--demo", action="store_true", help="Run on the bundled synthetic newborn VCF")
    a = ap.parse_args(argv)
    if a.demo:
        a.input = DEMO_VCF
    if not a.input:
        ap.error("--input is required (or use --demo)")
    r = run(a.input, a.output, a.rules, a.evidence, a.cache, a.question, argv=["newborn_panel_triage.py"] + (argv if argv is not None else sys.argv[1:]))
    o = r["overview"]
    print(f"Newborn Panel Triage v{VERSION}: sample {r['sample']['id']}")
    print(f"  genes {o['genes_screened']} | variants {o['variants_identified']} (ClinVar-verified {o['variants_verified_in_clinvar']}) | "
          f"high {o['high_priority_findings']} | investigate {o['further_investigation']} | not assessable {o['not_assessable']} | "
          f"low {o['low_priority']} | conflicting {o['conflicting_evidence']} | open questions {o['open_questions']}")
    if r.get("question"):
        print(f"  Q: {r['question']['question']}\n  {r['question']['status']}: {r['question']['statement']}")
    print(f"  outputs: {a.output.resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
