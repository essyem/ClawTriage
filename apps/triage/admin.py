from django.contrib import admin
from .models import AuditLog, DrugAudit, GeneResult, NewbornCase, VariantCall

admin.site.register(NewbornCase)
admin.site.register(GeneResult)
admin.site.register(VariantCall)
admin.site.register(DrugAudit)
admin.site.register(AuditLog)
