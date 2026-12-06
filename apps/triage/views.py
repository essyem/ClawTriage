from collections import Counter
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from .engine import NBS_KB, evaluate_nbs_gene, parse_pgx_markdown, parse_vcf
from .models import AuditLog, DrugAudit, GeneResult, NewbornCase, VariantCall


def _save_case_from_texts(vcf_text: str, pgx_text: str, user=None) -> NewbornCase:
    vcf_data = parse_vcf(vcf_text) if vcf_text else None
    pgx_data = parse_pgx_markdown(pgx_text) if pgx_text else None

    case = NewbornCase.objects.create(
        sample_id=vcf_data['sample_id'] if vcf_data else (pgx_data['pgx_input_id'] if pgx_data else 'DEMO'),
        reported_sex=vcf_data['reported_sex'] if vcf_data else '',
        sample_type=vcf_data['sample_type'] if vcf_data else 'DBS',
        contamination=vcf_data['contamination'] if vcf_data else None,
        vcf_sha256=vcf_data['sha256'] if vcf_data else '',
        pgx_sha256=pgx_data['pgx_sha256'] if pgx_data else '',
        pgx_input_id=pgx_data['pgx_input_id'] if pgx_data else '',
        created_by=user if (user and user.is_authenticated) else None,
    )

    if vcf_data:
        male = vcf_data['reported_sex'].upper().startswith('M')
        for kb_row in NBS_KB:
            gene = kb_row[0]
            g_vars = [r for r in vcf_data['recs'] if r['gene'] == gene]
            res = evaluate_nbs_gene(kb_row, g_vars, vcf_data['cov'], male)
            gr = GeneResult.objects.create(
                case=case,
                section='nbs',
                gene=res['gene'],
                about=res['about'],
                inheritance=res['inheritance'],
                confirm_test=res['confirm_test'],
                pct_20x=res['pct_20x'],
                mean_dp=res['mean_dp'],
                verdict=res['verdict'],
                verdict_label=res['verdict_label'],
                bucket=res['bucket'],
                can_say=res['can_say'],
                open_questions=res['open_questions'],
            )
            VariantCall.objects.bulk_create([
                VariantCall(
                    gene_result=gr,
                    chrom=v['chrom'],
                    pos=v['pos'],
                    hgvsc=v['hgvsc'],
                    hgvsp=v['hgvsp'],
                    gt=v['gt'],
                    dp=v['dp'],
                    gq=v['gq'],
                    clnsig=v['clnsig'],
                    qc_ok=v['qc_ok'],
                )
                for v in res['variants']
            ])

    if pgx_data:
        GeneResult.objects.bulk_create([
            GeneResult(
                case=case,
                section='pgx',
                gene=g['gene'],
                about=g['about'],
                diplotype=g['diplotype'],
                phenotype=g['phenotype'],
                verdict=g['verdict'],
                verdict_label=g['verdict_label'],
                bucket=g['bucket'],
                can_say=g['can_say'],
                open_questions=g['open_questions'],
            )
            for g in pgx_data['genes']
        ])
        DrugAudit.objects.bulk_create([
            DrugAudit(case=case, **d) for d in pgx_data['drugs']
        ])

    AuditLog.objects.create(
        user=user if (user and user.is_authenticated) else None,
        action='UPLOAD_CASE',
        resource=case.sample_id,
        input_sha256=case.vcf_sha256 or case.pgx_sha256,
    )
    return case


def dashboard(request):
    case_id = request.GET.get('case')
    case = NewbornCase.objects.filter(pk=case_id).first() if case_id else NewbornCase.objects.first()
    bucket_filter = request.GET.get('bucket', '')
    drug_filter = request.GET.get('drug_verdict', '')

    if not case and not case_id:
        from pathlib import Path
        from django.conf import settings
        from apps.triage.management.commands.seed_demo_case import SIM_VCF
        pgx_path = Path(settings.BASE_DIR) / 'doc' / 'output' / 'pharmgx_20261205_080421' / 'report.md'
        pgx_text = pgx_path.read_text(encoding='utf-8') if pgx_path.exists() else ''
        case = _save_case_from_texts(SIM_VCF, pgx_text)

    if not case:
        return render(request, 'triage/dashboard.html', {'case': None})

    all_genes = list(case.gene_results.all())
    nbs_genes = [g for g in all_genes if g.section == 'nbs' and (not bucket_filter or g.bucket == bucket_filter)]
    pgx_genes = [g for g in all_genes if g.section == 'pgx' and (not bucket_filter or g.bucket == bucket_filter)]

    can_count = sum(1 for g in all_genes if g.bucket == 'can')
    cant_count = sum(1 for g in all_genes if g.bucket == 'cant')
    na_count = sum(1 for g in all_genes if g.bucket == 'na')
    total = max(1, len(all_genes))

    open_register = []
    reason_counts = Counter()
    for g in all_genes:
        for q in g.open_questions:
            open_register.append({'gene': g.gene, **q})
            reason_counts[q['type']] += 1

    drugs = case.drug_audits.all()
    if drug_filter:
        drugs = drugs.filter(audit_verdict=drug_filter)

    selected_gene = nbs_genes[0] if nbs_genes else (pgx_genes[0] if pgx_genes else None)

    return render(request, 'triage/dashboard.html', {
        'case': case,
        'cases': NewbornCase.objects.all()[:10],
        'nbs_genes': nbs_genes,
        'pgx_genes': pgx_genes,
        'selected_gene': selected_gene,
        'can_count': can_count,
        'cant_count': cant_count,
        'na_count': na_count,
        'total_genes': len(all_genes),
        'can_pct': round(can_count / total * 100, 1),
        'cant_pct': round(cant_count / total * 100, 1),
        'na_pct': round(na_count / total * 100, 1),
        'reason_counts': reason_counts.most_common(),
        'open_register': open_register,
        'drugs': drugs[:50],
        'bucket_filter': bucket_filter,
        'drug_filter': drug_filter,
    })


def gene_detail_partial(request, gene_id):
    gene = get_object_or_404(GeneResult, pk=gene_id)
    return render(request, 'triage/partials/gene_detail.html', {'gene': gene})


def upload_case(request):
    if request.method == 'POST':
        vcf_file = request.FILES.get('vcf_file')
        pgx_file = request.FILES.get('pgx_file')
        vcf_text = vcf_file.read().decode('utf-8', errors='replace') if vcf_file else ''
        pgx_text = pgx_file.read().decode('utf-8', errors='replace') if pgx_file else ''
        if not vcf_text and not pgx_text:
            messages.error(request, 'Please upload at least a VCF or a ClawBio PharmGx report.md.')
            return redirect('triage:upload')
        case = _save_case_from_texts(vcf_text, pgx_text, user=request.user)
        messages.success(request, f"Triaged case {case.sample_id} (SHA-256: {(case.vcf_sha256 or case.pgx_sha256)[:12]}...).")
        return redirect(f"/?case={case.pk}")
    return render(request, 'triage/upload.html')


def audit_log(request):
    action_q = request.GET.get('action', '').strip()
    resource_q = request.GET.get('resource', '').strip()
    logs = AuditLog.objects.all()
    if action_q:
        logs = logs.filter(action__icontains=action_q)
    if resource_q:
        logs = logs.filter(resource__icontains=resource_q)
    template = 'triage/partials/audit_rows.html' if request.headers.get('HX-Request') else 'triage/audit.html'
    return render(request, template, {'logs': logs[:100], 'action_q': action_q, 'resource_q': resource_q})


def landing(request):
    return render(request, 'triage/landing.html')


def interactive_report(request):
    return render(request, 'triage/interactive_report.html')


def clinician_portal(request):
    from django.http import HttpResponse
    from django.conf import settings
    portal_path = settings.BASE_DIR / 'hackathon_package' / 'Newborn Panel Triage - Hackathon Package' / '03 Clinician Portal.html'
    return HttpResponse(portal_path.read_text(encoding='utf-8'))


def manifest_json(request):
    from django.http import HttpResponse
    from django.conf import settings
    manifest_path = settings.BASE_DIR / 'static' / 'manifest.json'
    return HttpResponse(manifest_path.read_text(encoding='utf-8'), content_type='application/manifest+json')


def service_worker(request):
    from django.http import HttpResponse
    from django.conf import settings
    sw_path = settings.BASE_DIR / 'static' / 'sw.js'
    return HttpResponse(sw_path.read_text(encoding='utf-8'), content_type='application/javascript')
