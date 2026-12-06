from django.urls import path
from . import views

app_name = 'triage'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('gene/<int:gene_id>/', views.gene_detail_partial, name='gene_detail'),
    path('upload/', views.upload_case, name='upload'),
    path('audit/', views.audit_log, name='audit'),
]
