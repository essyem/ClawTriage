from django.conf import settings
from django.db import models


class NewbornCase(models.Model):
    sample_id = models.CharField(max_length=80)
    reported_sex = models.CharField(max_length=10, blank=True, default='M')
    sample_type = models.CharField(max_length=40, blank=True, default='DBS')
    contamination = models.FloatField(null=True, blank=True)
    vcf_sha256 = models.CharField(max_length=64, blank=True)
    pgx_sha256 = models.CharField(max_length=64, blank=True)
    pgx_input_id = models.CharField(max_length=120, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.sample_id} ({self.sample_type})"


class GeneResult(models.Model):
    BUCKET_CHOICES = (
        ('can', 'Can conclude'),
        ('cant', 'Cannot conclude'),
        ('na', 'Could not be assessed'),
    )
    SECTION_CHOICES = (
        ('nbs', 'Newborn Screening'),
        ('pgx', 'Medication Safety (PGx)'),
    )

    case = models.ForeignKey(NewbornCase, on_delete=models.CASCADE, related_name='gene_results')
    section = models.CharField(max_length=10, choices=SECTION_CHOICES, default='nbs')
    gene = models.CharField(max_length=40)
    about = models.CharField(max_length=200, blank=True)
    inheritance = models.CharField(max_length=10, blank=True)
    confirm_test = models.CharField(max_length=200, blank=True)
    pct_20x = models.FloatField(null=True, blank=True)
    mean_dp = models.FloatField(null=True, blank=True)
    diplotype = models.CharField(max_length=150, blank=True)
    phenotype = models.CharField(max_length=180, blank=True)
    verdict = models.CharField(max_length=20)
    verdict_label = models.CharField(max_length=50)
    bucket = models.CharField(max_length=10, choices=BUCKET_CHOICES)
    can_say = models.JSONField(default=list)
    open_questions = models.JSONField(default=list)

    class Meta:
        ordering = ['section', 'bucket', 'gene']

    def __str__(self):
        return f"{self.gene} ({self.verdict_label})"


class VariantCall(models.Model):
    gene_result = models.ForeignKey(GeneResult, on_delete=models.CASCADE, related_name='variants')
    chrom = models.CharField(max_length=20)
    pos = models.CharField(max_length=30)
    hgvsc = models.CharField(max_length=120, blank=True)
    hgvsp = models.CharField(max_length=120, blank=True)
    gt = models.CharField(max_length=20)
    dp = models.FloatField(null=True, blank=True)
    gq = models.FloatField(null=True, blank=True)
    clnsig = models.CharField(max_length=100, blank=True)
    qc_ok = models.BooleanField(default=True)


class DrugAudit(models.Model):
    case = models.ForeignKey(NewbornCase, on_delete=models.CASCADE, related_name='drug_audits')
    drug_name = models.CharField(max_length=120)
    brand_names = models.CharField(max_length=150, blank=True)
    gene = models.CharField(max_length=80)
    report_status = models.CharField(max_length=60)
    audit_verdict = models.CharField(max_length=20)
    why = models.TextField(blank=True)

    class Meta:
        ordering = ['audit_verdict', 'drug_name']


class AuditLog(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=40)
    resource = models.CharField(max_length=120, blank=True)
    input_sha256 = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
