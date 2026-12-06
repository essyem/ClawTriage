from django.test import TestCase
from django.urls import reverse
from apps.triage.models import NewbornCase
from apps.triage.views import _save_case_from_texts


class NewbornTriageTests(TestCase):
    def test_vcf_triage_and_htmx_detail(self):
        vcf = """##fileformat=VCFv4.2
##SAMPLE_META=<ID=NB-TEST-01,ReportedSex=M,Contamination=0.002,SampleType=DBS>
##PANEL_COVERAGE=<Gene=PAH,MeanDP=120,Pct20x=99.0>
#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tNB-TEST-01
chr12\t102840507\t.\tG\tA\t900\tPASS\tGENE=PAH;HGVSc=c.1222C>T;HGVSp=p.Arg408Trp;CLNSIG=Pathogenic\tGT:DP:GQ:AD\t0/1:88:99:45,43
chr12\t102852890\t.\tC\tT\t820\tPASS\tGENE=PAH;HGVSc=c.1066-11G>A;HGVSp=.;CLNSIG=Pathogenic\tGT:DP:GQ:AD\t0/1:74:99:36,38
"""
        case = _save_case_from_texts(vcf, '')
        self.assertEqual(NewbornCase.objects.count(), 1)
        pah = case.gene_results.get(gene='PAH')
        self.assertEqual(pah.verdict, 'phase')
        self.assertEqual(pah.bucket, 'cant')

        resp = self.client.get(reverse('triage:gene_detail', args=[pah.pk]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Phase unknown')
