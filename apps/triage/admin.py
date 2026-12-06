from django.contrib import admin
from .models import AIAgentConfig, AuditLog, DrugAudit, GeneResult, NewbornCase, VariantCall


@admin.register(NewbornCase)
class NewbornCaseAdmin(admin.ModelAdmin):
    list_display = ('sample_id', 'sample_type', 'reported_sex', 'contamination', 'created_at')
    list_filter = ('sample_type', 'reported_sex')
    search_fields = ('sample_id',)


@admin.register(GeneResult)
class GeneResultAdmin(admin.ModelAdmin):
    list_display = ('gene', 'section', 'bucket', 'verdict_label', 'case')
    list_filter = ('section', 'bucket', 'verdict_label')
    search_fields = ('gene', 'case__sample_id')


@admin.register(VariantCall)
class VariantCallAdmin(admin.ModelAdmin):
    list_display = ('id', 'gene_result')


@admin.register(DrugAudit)
class DrugAuditAdmin(admin.ModelAdmin):
    list_display = ('drug_name', 'report_status', 'audit_verdict', 'case')
    list_filter = ('audit_verdict',)
    search_fields = ('drug_name',)


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('action', 'resource', 'user', 'created_at')
    list_filter = ('action',)
    search_fields = ('resource', 'input_sha256')


@admin.register(AIAgentConfig)
class AIAgentConfigAdmin(admin.ModelAdmin):
    list_display = ('name', 'role', 'provider', 'model_name', 'is_active', 'priority', 'updated_at')
    list_filter = ('provider', 'is_active')
    list_editable = ('is_active', 'priority')
    search_fields = ('name', 'role', 'model_name')
    ordering = ('priority', 'name')
