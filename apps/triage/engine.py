import hashlib
import re

NBS_KB = [
    ('PAH', 'Phenylketonuria (PKU)', 'AR', 'Blood phenylalanine', None),
    ('ACADM', 'MCAD deficiency', 'AR', 'Acylcarnitines (C8)', None),
    ('ACADVL', 'VLCAD deficiency', 'AR', 'Acylcarnitines (C14:1)', None),
    ('GALT', 'Classic galactosemia', 'AR', 'GALT enzyme activity', None),
    ('BTD', 'Biotinidase deficiency', 'AR', 'Serum biotinidase activity', None),
    ('CFTR', 'Cystic fibrosis', 'AR', 'IRT, then sweat chloride', None),
    ('HBB', 'Sickle cell disease / β-thalassemia', 'AR', 'Hb HPLC or electrophoresis', None),
    ('HBA1/HBA2', 'α-thalassemia', 'AR', 'Hb HPLC, gap-PCR / MLPA', 'α-globin gene deletions are invisible to short-read calling; use Gap-PCR or MLPA.'),
    ('GAA', 'Pompe disease', 'AR', 'GAA enzyme activity', None),
    ('IDUA', 'MPS I', 'AR', 'IDUA enzyme activity', None),
    ('ABCD1', 'X-linked adrenoleukodystrophy', 'XL', 'C26:0-lysophosphatidylcholine', None),
    ('IL2RG', 'X-linked SCID', 'XL', 'TREC assay, lymphocyte subsets', None),
    ('ADA', 'ADA-SCID', 'AR', 'TREC, ADA activity', None),
    ('G6PD', 'G6PD deficiency', 'XL', 'G6PD enzyme activity', None),
    ('SMN1', 'Spinal muscular atrophy', 'AR', 'SMN1 exon 7 copy number (qPCR / MLPA)', 'SMN2 is nearly identical to SMN1; copy number cannot be called from short reads.'),
    ('CYP21A2', 'Congenital adrenal hyperplasia', 'AR', '17-OHP, then CYP21A2 long-range PCR', 'CYP21A1P pseudogene is ~98% identical; use long-range PCR or MLPA.'),
    ('MMUT', 'Methylmalonic acidemia', 'AR', 'Acylcarnitines (C3), urine organic acids', None),
    ('IVD', 'Isovaleric acidemia', 'AR', 'Acylcarnitines (C5)', None),
    ('GCDH', 'Glutaric acidemia type I', 'AR', 'Acylcarnitines (C5DC)', None),
    ('SLC22A5', 'Carnitine uptake defect', 'AR', 'Free carnitine (C0)', None),
    ('FAH', 'Tyrosinemia type I', 'AR', 'Succinylacetone', None),
    ('TSHR', 'Congenital hypothyroidism', 'AR', 'TSH / free T4', None),
]


def _kv(text, sep):
    out = {}
    for part in text.split(sep):
        if '=' in part:
            k, v = part.split('=', 1)
            out[k.strip()] = v.strip()
    return out


def parse_vcf(vcf_text: str) -> dict:
    meta, cov, recs = {}, {}, []
    sample = ''
    for line in vcf_text.splitlines():
        if not line:
            continue
        if line.startswith('##'):
            m_cov = re.match(r'^##PANEL_COVERAGE=<(.*)>$', line)
            if m_cov:
                o = _kv(m_cov.group(1), ',')
                if 'Gene' in o:
                    cov[o['Gene']] = {
                        'mean': float(o['MeanDP']) if o.get('MeanDP') else None,
                        'p20': float(o['Pct20x']) if o.get('Pct20x') else 0.0,
                    }
            m_meta = re.match(r'^##SAMPLE_META=<(.*)>$', line)
            if m_meta:
                meta.update(_kv(m_meta.group(1), ','))
            continue
        if line.startswith('#'):
            parts = line.split('\t')
            sample = parts[9] if len(parts) > 9 else ''
            continue
        f = line.split('\t')
        if len(f) < 10:
            continue
        info = _kv(f[7], ';')
        fmt_keys = f[8].split(':')
        fmt_vals = f[9].split(':')
        fmt = dict(zip(fmt_keys, fmt_vals))
        recs.append({
            'chrom': f[0],
            'pos': f[1],
            'filter': f[6],
            'gene': info.get('GENE', ''),
            'hgvsc': info.get('HGVSc', ''),
            'hgvsp': '' if info.get('HGVSp') in (None, '.') else info.get('HGVSp', ''),
            'clnsig': info.get('CLNSIG', 'not classified').replace('_', ' '),
            'gt': fmt.get('GT', ''),
            'dp': float(fmt['DP']) if fmt.get('DP') not in (None, '.', '') else None,
            'gq': float(fmt['GQ']) if fmt.get('GQ') not in (None, '.', '') else None,
        })
    return {
        'sample_id': meta.get('ID') or sample or 'unnamed',
        'reported_sex': meta.get('ReportedSex', 'M'),
        'sample_type': meta.get('SampleType', 'DBS'),
        'contamination': float(meta['Contamination']) if meta.get('Contamination') else None,
        'cov': cov,
        'recs': recs,
        'sha256': hashlib.sha256(vcf_text.encode('utf-8')).hexdigest(),
    }


def evaluate_nbs_gene(kb_row, variants, cov_map, male, cov_thresh=95.0, dp_thresh=20, gq_thresh=30):
    gene, cond, inh, test, lim = kb_row
    c = cov_map.get(gene)
    cov_ok = bool(c and c['p20'] >= cov_thresh)
    can_say, open_q = [], []

    plp_ok, bad_qc, vus_ok = [], [], []
    evaluated_vars = []
    for v in variants:
        dp_ok = v['dp'] is not None and v['dp'] >= dp_thresh
        gq_ok = v['gq'] is not None and v['gq'] >= gq_thresh
        filt_ok = v['filter'] in ('PASS', '.')
        qc_ok = dp_ok and gq_ok and filt_ok
        sig = v['clnsig'].lower()
        is_benign = 'benign' in sig
        is_plp = 'pathogenic' in sig and not is_benign

        evaluated_vars.append({**v, 'qc_ok': qc_ok})
        if is_plp and qc_ok:
            plp_ok.append(v)
        elif not is_benign and not qc_ok:
            bad_qc.append(v)
        elif not is_benign and qc_ok and not is_plp:
            vus_ok.append(v)

    het_plp = [v for v in plp_ok if v['gt'] in ('0/1', '0|1', '1|0')]
    hom_plp = [v for v in plp_ok if v['gt'] in ('1/1', '1|1')]
    hemi_plp = [v for v in plp_ok if v['gt'] == '1' or (inh == 'XL' and male and v['gt'] in ('1/1', '1'))]

    if (inh == 'XL' and male and hemi_plp) or (not (inh == 'XL' and male) and hom_plp):
        verdict, label, bucket = 'pos', 'Positive genotype', 'can'
        can_say.append(f"Genotype consistent with {cond}.")
        open_q.append({'type': 'Genotype ≠ phenotype', 'what': 'Severity & current status', 'why': 'Genotype predicts risk, not enzyme level.', 'next': test})
    elif inh == 'AR' and len(het_plp) >= 2:
        verdict, label, bucket = 'phase', 'Phase unknown', 'cant'
        open_q.append({'type': 'Phase unknown', 'what': f'Whether the two {gene} variants are in trans or cis', 'why': 'Short-read data are unphased.', 'next': f'Parental testing; {test}'})
    elif bad_qc or vus_ok:
        verdict, label, bucket = 'unc', 'Uncertain', 'cant'
        if bad_qc:
            open_q.append({'type': 'Failed quality check', 'what': f'{gene} variant call reliability', 'why': f'Below DP≥{dp_thresh} or GQ≥{gq_thresh} or FILTER!=PASS.', 'next': 'Sanger confirmation or repeat sample'})
        if vus_ok:
            open_q.append({'type': 'Uncertain variant', 'what': f'Clinical meaning of {gene} VUS', 'why': 'Insufficient evidence for pathogenicity.', 'next': f'{test}; family testing'})
    elif plp_ok:
        verdict, label, bucket = 'car', 'Carrier', 'can'
        can_say.append(f"One pathogenic {gene} variant detected.")
        open_q.append({'type': 'Second variant not excluded', 'what': f'Hidden second {gene} variant', 'why': 'Deep intronic or exon deletions are not excluded.', 'next': test})
    elif lim or not cov_ok:
        verdict, label, bucket = 'na', 'Not assessable', 'na'
        open_q.append({'type': 'Method cannot see it' if lim else 'Low coverage', 'what': f'{gene} screening', 'why': lim or f'Coverage below {cov_thresh}% at 20×.', 'next': test})
    else:
        verdict, label, bucket = 'nf', 'No finding', 'can'
        can_say.append(f"No reportable variant; {c['p20']}% read at ≥20×.")

    return {
        'section': 'nbs',
        'gene': gene,
        'about': cond,
        'inheritance': inh,
        'confirm_test': test,
        'pct_20x': c['p20'] if c else None,
        'mean_dp': c['mean'] if c else None,
        'verdict': verdict,
        'verdict_label': label,
        'bucket': bucket,
        'can_say': can_say,
        'open_questions': open_q,
        'variants': evaluated_vars,
    }


def parse_pgx_markdown(md_text: str) -> dict:
    sha = hashlib.sha256(md_text.encode('utf-8')).hexdigest()
    input_m = re.search(r'\*\*Input\*\*:\s*`?([^\n`]+)`?', md_text)
    genes = []
    drugs = []
    in_genes, in_drugs = False, False

    for line in md_text.splitlines():
        s = line.strip()
        if s.startswith('## Gene Profiles'):
            in_genes, in_drugs = True, False
            continue
        if s.startswith('## Complete Drug Recommendations'):
            in_drugs, in_genes = True, False
            continue
        if s.startswith('## '):
            in_genes = in_drugs = False
            continue

        if in_genes and s.startswith('|') and not s.startswith('| Gene') and not s.startswith('|---'):
            cols = [c.strip().replace('\\*', '*') for c in s.strip('|').split('|')]
            if len(cols) >= 4:
                g, full, dip, phen = cols[0], cols[1], cols[2], cols[3]
                if 'not assessed' in dip.lower():
                    v, lbl, bkt = 'na', 'Not tested', 'na'
                elif 'indeterminate' in phen.lower():
                    v, lbl, bkt = 'cant', 'Indeterminate', 'cant'
                else:
                    v, lbl, bkt = 'ok', 'Call stands', 'can'
                genes.append({
                    'section': 'pgx',
                    'gene': g,
                    'about': full,
                    'diplotype': dip,
                    'phenotype': phen,
                    'verdict': v,
                    'verdict_label': lbl,
                    'bucket': bkt,
                    'can_say': [f"{dip} → {phen}"] if bkt == 'can' else [],
                    'open_questions': [{'type': 'Not tested' if bkt == 'na' else 'Indeterminate', 'what': f'{g} status', 'why': phen, 'next': f'Clinical {g} genotyping'}] if bkt != 'can' else [],
                })

        if in_drugs and s.startswith('|') and not s.startswith('| Drug') and not s.startswith('|---'):
            cols = [c.strip() for c in s.strip('|').split('|')]
            if len(cols) >= 5:
                drug, brand, _, gene, status = cols[0], cols[1], cols[2], cols[3], cols[4].upper()
                if 'AVOID' in status:
                    av, why = 'over', 'Report says AVOID; CPIC often recommends genotype-guided dose reduction.'
                elif 'INDETERMINATE' in status:
                    av, why = 'cant', 'Gene diplotype indeterminate; clinical testing recommended.'
                else:
                    av, why = 'ok', 'Agrees with gene call and CPIC direction.'
                drugs.append({
                    'drug_name': drug,
                    'brand_names': brand,
                    'gene': gene,
                    'report_status': status,
                    'audit_verdict': av,
                    'why': why,
                })

    return {
        'pgx_sha256': sha,
        'pgx_input_id': input_m.group(1).strip() if input_m else '',
        'genes': genes,
        'drugs': drugs,
    }
