from django.urls import path
from . import views

app_name = 'triage'

urlpatterns = [
    path('', views.landing, name='landing'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('report/', views.interactive_report, name='interactive_report'),
    path('portal/', views.clinician_portal, name='clinician_portal'),
    path('manifest.json', views.manifest_json, name='manifest_json'),
    path('sw.js', views.service_worker, name='service_worker'),
    path('gene/<int:gene_id>/', views.gene_detail_partial, name='gene_detail'),
    path('upload/', views.upload_case, name='upload'),
    path('audit/', views.audit_log, name='audit'),
]
