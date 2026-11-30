import sys, os
sys.path.insert(0, os.getcwd())
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings.development')
import django
django.setup()
from apps.accounts.models import User
from apps.locations.models import District, Facility
from apps.diseases.models import Disease
from apps.reporting.models import ReportingPeriod, DiseaseReport
from apps.early_warning.models import AlertRule, Alert
from apps.notifications.models import Notification
from django.db.models import Sum

print('=== CURRENT DATABASE COUNTS ===')
print(f'Users: {User.objects.count()}')
print(f'Districts: {District.objects.count()}')
print(f'Facilities: {Facility.objects.count()}')
print(f'Diseases: {Disease.objects.count()}')
print(f'ReportingPeriods: {ReportingPeriod.objects.count()}')
print(f'DiseaseReports: {DiseaseReport.objects.count()}')
print(f'AlertRules: {AlertRule.objects.count()}')
print(f'Alerts: {Alert.objects.count()}')
print(f'Notifications: {Notification.objects.count()}')
print()

print('=== DEMO USERS ===')
for u in User.objects.filter(username__startswith='demo_'):
    print(f'  pk={u.pk} | username={u.username} | role={u.role} | is_staff={u.is_staff} | is_superuser={u.is_superuser}')
print()

print('=== ALL DISTRICTS ===')
for d in District.objects.all():
    print(f'  pk={d.pk} | code={d.code} | name={d.name}')
print()

print('=== FACILITIES PER DISTRICT ===')
for d in District.objects.all():
    count = Facility.objects.filter(district=d).count()
    codes = list(Facility.objects.filter(district=d).values_list('code', flat=True))
    print(f'  district={d.code} | count={count} | codes={codes}')
print()

print('=== DISEASES ===')
for d in Disease.objects.all():
    print(f'  pk={d.pk} | code={d.code} | name={d.name}')
print()

print('=== REPORTING PERIODS ===')
for p in ReportingPeriod.objects.all().order_by('start_date'):
    print(f'  pk={p.pk} | name={p.name} | start={p.start_date} | end={p.end_date} | closed={p.is_closed}')
print()

# FLU totals by period for DEMO_D01
print('=== FLU TOTALS BY PERIOD FOR DEMO_D01 ===')
flu = Disease.objects.filter(code='FLU').first()
if flu:
    for p in ReportingPeriod.objects.all().order_by('start_date'):
        agg = DiseaseReport.objects.filter(
            period=p, disease=flu, status='APPROVED',
            facility__district__code='DEMO_D01'
        ).aggregate(total=Sum('case_count'))
        print(f'  period={p.name} | total={agg["total"]}')

# COVID19 totals by period for DEMO_D02
print()
print('=== COVID19 TOTALS BY PERIOD FOR DEMO_D02 ===')
covid = Disease.objects.filter(code='COVID19').first()
if covid:
    for p in ReportingPeriod.objects.all().order_by('start_date'):
        agg = DiseaseReport.objects.filter(
            period=p, disease=covid, status='APPROVED',
            facility__district__code='DEMO_D02'
        ).aggregate(total=Sum('case_count'))
        print(f'  period={p.name} | total={agg["total"]}')

# All March 2023 district totals
print()
print('=== ALL MARCH 2023 APPROVED TOTALS BY DISTRICT/DISEASE ===')
march = ReportingPeriod.objects.filter(name='March 2023').first()
if march:
    agg = DiseaseReport.objects.filter(
        period=march, status='APPROVED'
    ).values(
        'facility__district__code', 'disease__code'
    ).annotate(total=Sum('case_count')).order_by('facility__district__code','disease__code')
    for a in agg:
        print(f'  district={a["facility__district__code"]} | disease={a["disease__code"]} | total={a["total"]}')

print()
print('=== ALERT RULES ===')
for r in AlertRule.objects.all():
    print(f'  pk={r.pk} | name={r.name} | disease={r.disease.code} | type={r.rule_type} | threshold={r.threshold_value} | periods={r.comparison_periods} | severity={r.severity}')

print()
print('=== ALERTS ===')
for a in Alert.objects.all():
    print(f'  pk={a.pk} | rule={a.rule.name} | dist={a.district.code} | disease={a.disease.code} | period={a.period.name} | observed={a.observed_cases} | baseline={a.baseline_cases} | pct={a.percentage_increase} | severity={a.severity}')

print()
print('=== NOTIFICATIONS ===')
for n in Notification.objects.all():
    print(f'  pk={n.pk} | recipient={n.recipient.username} | title={n.title}')

print()
print('=== TOTAL REPORT COUNT ===')
print(f'Total DiseaseReports: {DiseaseReport.objects.count()}')
print(f'Demo reports (reported_by demo_superadmin): {DiseaseReport.objects.filter(reported_by__username="demo_superadmin").count()}')
