from pathlib import Path
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from apps.triage.views import _save_case_from_texts

SIM_VCF = """##fileformat=VCFv4.2
##reference=GRCh38
##SAMPLE_META=<ID=NB-SIM-0042,ReportedSex=M,Contamination=0.004,SampleType=DBS>
##PANEL_COVERAGE=<Gene=PAH,MeanDP=142,Pct20x=99.6>
##PANEL_COVERAGE=<Gene=ACADM,MeanDP=155,Pct20x=100>
##PANEL_COVERAGE=<Gene=ACADVL,MeanDP=131,Pct20x=98.9>
##PANEL_COVERAGE=<Gene=GALT,MeanDP=118,Pct20x=97.8>
##PANEL_COVERAGE=<Gene=BTD,MeanDP=127,Pct20x=99.1>
##PANEL_COVERAGE=<Gene=CFTR,MeanDP=139,Pct20x=99.3>
##PANEL_COVERAGE=<Gene=HBB,MeanDP=160,Pct20x=100>
##PANEL_COVERAGE=<Gene=HBA1/HBA2,MeanDP=48,Pct20x=71.2>
##PANEL_COVERAGE=<Gene=GAA,MeanDP=112,Pct20x=96.5>
##PANEL_COVERAGE=<Gene=IDUA,MeanDP=61,Pct20x=82.4>
##PANEL_COVERAGE=<Gene=ABCD1,MeanDP=88,Pct20x=93.0>
##PANEL_COVERAGE=<Gene=IL2RG,MeanDP=104,Pct20x=100>
##PANEL_COVERAGE=<Gene=ADA,MeanDP=121,Pct20x=98.2>
##PANEL_COVERAGE=<Gene=G6PD,MeanDP=97,Pct20x=99.0>
##PANEL_COVERAGE=<Gene=SMN1,MeanDP=22,Pct20x=64.0>
##PANEL_COVERAGE=<Gene=CYP21A2,MeanDP=19,Pct20x=58.5>
##PANEL_COVERAGE=<Gene=MMUT,MeanDP=133,Pct20x=99.5>
##PANEL_COVERAGE=<Gene=IVD,MeanDP=128,Pct20x=98.7>
##PANEL_COVERAGE=<Gene=GCDH,MeanDP=70,Pct20x=88.9>
##PANEL_COVERAGE=<Gene=SLC22A5,MeanDP=136,Pct20x=99.4>
##PANEL_COVERAGE=<Gene=FAH,MeanDP=129,Pct20x=99.2>
##PANEL_COVERAGE=<Gene=TSHR,MeanDP=117,Pct20x=97.0>
#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tNB-SIM-0042
chr1\t75761161\t.\tA\tG\t760\tPASS\tGENE=ACADM;HGVSc=c.985A>G;HGVSp=p.Lys329Glu;CLNSIG=Pathogenic\tGT:DP:GQ:AD\t0/1:96:99:50,46
chr3\t15645186\t.\tG\tC\t990\tPASS\tGENE=BTD;HGVSc=c.1330G>C;HGVSp=p.Asp444His;CLNSIG=Pathogenic\tGT:DP:GQ:AD\t1/1:77:99:0,77
chr9\t34648167\t.\tA\tG\t48\tLowQual\tGENE=GALT;HGVSc=c.563A>G;HGVSp=p.Gln188Arg;CLNSIG=Pathogenic\tGT:DP:GQ:AD\t0/1:12:25:8,4
chr12\t102840507\t.\tG\tA\t900\tPASS\tGENE=PAH;HGVSc=c.1222C>T;HGVSp=p.Arg408Trp;CLNSIG=Pathogenic\tGT:DP:GQ:AD\t0/1:88:99:45,43
chr12\t102852890\t.\tC\tT\t820\tPASS\tGENE=PAH;HGVSc=c.1066-11G>A;HGVSp=.;CLNSIG=Pathogenic\tGT:DP:GQ:AD\t0/1:74:99:36,38
chrX\t154532439\t.\tG\tA\t1500\tPASS\tGENE=G6PD;HGVSc=c.563C>T;HGVSp=p.Ser188Phe;CLNSIG=Pathogenic\tGT:DP:GQ:AD\t1:92:99:0,92
"""


class Command(BaseCommand):
    help = 'Seed demo newborn case, ClawBio PharmGx report, and RBAC demo users'

    def handle(self, *args, **options):
        for uname, pw, staff in [
            ('clinician_demo', 'demo-clinician-pass', False),
            ('researcher_demo', 'demo-researcher-pass', False),
            ('admin_demo', 'demo-admin-pass', True),
        ]:
            u, created = User.objects.get_or_create(username=uname, defaults={'is_staff': staff, 'is_superuser': staff})
            if created:
                u.set_password(pw)
                u.save()

        pgx_path = Path('/home/essyem/repo/clawbio/output/pharmgx_20261205_080421/report.md')
        pgx_text = pgx_path.read_text(encoding='utf-8') if pgx_path.exists() else ''
        case = _save_case_from_texts(SIM_VCF, pgx_text)
        self.stdout.write(self.style.SUCCESS(f"Seeded {case.sample_id} with {case.gene_results.count()} gene results and {case.drug_audits.count()} drug audits."))
