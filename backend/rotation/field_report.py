"""Evidence-only field report. No generative model and no changes to ranking."""
from statistics import mean

from django.utils import timezone
from climate.providers import DEPTHS
from coreui.models import WaterSettings, WaterEvent
from coreui.views import local_now
from coreui.water import irrigation
from .algorithms.catalog import crops, stage_at
from .algorithms.alert_tree import history_alerts
from .algorithms.scoring import Scorer
from .algorithms.periods import for_archive
from .algorithms.knn import observation_quality
from .engine import budget_for
from .views import linked_snapshot, forecast_response

SOIL = {
    'sand': 'Sand · coarse particles|ریت · موٹے ذرات',
    'silt': 'Silt · medium particles|گاد · درمیانے ذرات',
    'clay': 'Clay · fine particles|چکنی مٹی · باریک ذرات',
    'phh2o': 'pH in water · below 7 acidic, above 7 alkaline|پی ایچ · سات سے کم تیزابی، زیادہ الکلائن',
    'soc': 'Organic carbon · stored carbon|نامیاتی کاربن · ذخیرہ شدہ کاربن',
    'nitrogen': 'Total nitrogen · not plant availability|کل نائٹروجن · فصل کو دستیابی نہیں',
    'bdod': 'Bulk density · mass per volume|کثافت · فی حجم وزن',
    'cfvo': 'Coarse fragments · gravel volume|کنکریوں کا حجمی تناسب',
}


def number(value):
    return round(value, 2) if isinstance(value, (int, float)) else None


def build(run, slug, public=False):
    """Assemble a bilingual snapshot. Private rows are omitted at construction."""
    field, inputs, result = run.field, run.inputs, run.results
    archive = run.historical_snapshot
    h = archive.payload
    trace = result['trace']
    catalog = crops()
    crop = catalog[slug]
    budget = budget_for(inputs)
    profile = {int(k): v for k, v in result['monthly_profile'].items()}
    first, last = budget.span(0, slug)
    months = [i % 12 + 1 for i in range(first, last)]
    now = timezone.now()
    sections = []
    span = f"{h['date_start']} – {h['date_end']}"
    confidence = h.get('confidence', 'unknown')
    climate = 'NASA POWER · ' + span

    def section(title, source=climate, quality=confidence):
        sections.append(dict(title=title, source=source, confidence=quality, rows=[]))

    def row(label, value=None, unit=''):
        sections[-1]['rows'].append(dict(label=label, value=value, unit=unit))

    section('Field summary|کھیت کا خلاصہ', 'AgroShift · ' + climate)
    if not public:
        row('Field|کھیت', field.name)
        row('Coordinates|مقام', ', '.join(map(str, inputs['location'])))
        row('Area|رقبہ', str(field.area_acres) if field.area_acres is not None else None, 'ac')
        row('Current crops|موجودہ فصلیں', ', '.join(field.current_crops) or None)
    row('Selected crop|منتخب فصل', slug)
    row('Crop season|فصل کا موسم', crop['season'])
    row('Rotation starts|گردش کا آغاز', inputs['start_season'])
    row('Lowest variable coverage|کم ترین موسمی کوریج',
        number(100 * min(h['coverage'].values())) if h.get('coverage') else None, '%')
    row('Archive retrieved · UTC|ریکارڈ کا حصول', archive.fetched_at.date().isoformat())

    knn = trace.get('knn', {})
    quality = observation_quality(knn)
    section('Climate history & similar seasons|موسمی تاریخ اور ملتے جلتے موسم',
            quality='partial' if confidence == 'complete' and quality != 'complete' else confidence)
    years = for_archive(h, inputs['location']).get('years', {})
    records = []
    for year in range(int(h['date_start'][:4]), int(h['date_end'][:4])+1):
        annual = years.get(str(year), {}).get('annual', {})
        values = [annual.get('means', {}).get('T2M'), annual.get('rain_mm'), annual.get('radiation_mj_m2'),
                  annual.get('heat_days'), annual.get('frost_days'), annual.get('longest_observed_dry_days')]
        if annual.get('status') == 'complete' and None not in values:
            records.append(values)
        else:
            row('Incomplete year|نامکمل سال', year)
    row('Complete calendar years|مکمل سال', len(records))
    if records:
        for i, (label, unit) in enumerate([
            ('Mean temperature|اوسط درجہ حرارت','°C'), ('Annual rain|سالانہ بارش','mm'),
            ('Annual solar energy|سالانہ شمسی توانائی','MJ/m²'), ('Days above 35°C|۳۵ ڈگری سے گرم دن','days'),
            ('Days at or below 0°C|صفر یا کم درجہ حرارت','days'),
            ('Longest dry spell per year · rain below 1 mm|سالانہ طویل ترین خشک دورانیہ','days')]):
            series = [v[i] for v in records]
            row(label, number(mean(series)), unit)
            if i < 3 and len(records) == 20:
                row('Last decade mean minus first|آخری دہائی کا اوسط منفی پہلی دہائی',
                    number(mean(series[10:])-mean(series[:10])), unit)
    clusters = trace.get('kmeans', {})
    row('K-Means separation|گروہوں کی تفریق', clusters.get('quality'))
    for group in clusters.get('groups', []):
        row(group['label'] or 'ambiguous', ', '.join(map(str, group['years'])))
    row('KNN · requested through|مطلوبہ آخری تاریخ', knn.get('requested_through'))
    row('KNN · observed through|مشاہدے کی آخری تاریخ', knn.get('observed_through'))
    for n in knn.get('neighbors', []):
        row(f"{n['season_start_year']} · distance / rain / hot days / frost days|{n['season_start_year']} · فاصلہ، بارش، گرم دن، پالا",
            f"{number(n['distance'])} / {number(n['features']['rain_mm'])} mm / {n['observations']['heat_days_over_35_c']} / {n['observations']['frost_days_at_or_below_zero_c']}")
    if not knn.get('neighbors'):
        row('Similar seasons|مماثل موسم')

    soil = linked_snapshot(field, 'soilgrids')
    soil_ok = soil and soil.expires_at > now
    layers = {(v['property'],v['depth']):v for v in soil.payload['values']} if soil_ok else {}
    section('Soil by depth|گہرائی کے لحاظ سے مٹی', 'ISRIC SoilGrids · ' +
            (soil.fetched_at.date().isoformat() if soil_ok else '—'),
            soil.payload.get('confidence','partial') if soil_ok else 'unavailable')
    row('Depth order|گہرائی کی ترتیب', ' / '.join(DEPTHS))
    for key, label in SOIL.items():
        cells = [layers.get((key,d), {}) for d in DEPTHS]
        row(label, ' / '.join(str(v['mean']) if v.get('mean') is not None else '—' for v in cells),
            next((v['unit'] for v in cells if v.get('unit')), ''))
    row('A dash marks an absent or expired layer. No values were imputed.|لکیر گم شدہ یا پرانی تہہ کی علامت ہے۔ اندازے نہیں لگائے گئے۔','')
    row('Crop-specific soil limits not verified. Confirm with a soil test.|فصل کی مخصوص حدود دستیاب نہیں۔ مٹی کا ٹیسٹ کرائیں۔','')

    section('Crop suitability · climate only|فصل کی موزونیت · صرف موسم', climate+' · catalog v1')
    scorer = Scorer(profile, inputs['water_access'], inputs['soil'], budget)
    risks = [risk for _, sensitive, risk in scorer.evidence[slug] if sensitive]
    score = number(100*(1-mean(risks))) if risks and None not in risks else None
    row('Climate fit · 100 minus mean stage risk (%)|موسمی موزونیت · سو منفی مراحل کا اوسط خطرہ', score, '/100')
    row('Temperature evidence uses heat and frost exposure. No verified optimum temperature range.|درجہ حرارت کا جائزہ گرمی اور پالے کی بنیاد پر ہے۔ مثالی حد کی تصدیق نہیں ہوئی۔','')
    row('Heat / frost / drought tolerance|گرمی، پالا اور خشک سالی کی برداشت',
        ' / '.join(str(crop[k+'_tolerance']) for k in ('heat','frost','drought')), '/5')
    for i, month in enumerate(months):
        stage = stage_at(crop,i)
        risk = scorer.evidence[slug][i][2]
        row(f"Month {month} · {stage['key']}|مہینہ {month} · {stage['key']}",
            ', '.join(stage['hazards']) + (' · '+str(number(100*risk))+'%' if risk is not None else ' · —'))
    row('Only sensitive stages count. This is not a yield estimate.|صرف حساس مراحل شامل ہیں۔ یہ پیداوار کا تخمینہ نہیں۔','')

    forecast = forecast_response(field) if not public else None
    section('Risks & tree decisions|خطرات اور فیصلوں کی وجہ', climate+' · decision tree')
    history = history_alerts([slug],budget,profile,inputs['soil'],inputs['water_access'],catalog)
    row('Tree tests · ✓ true, × false. Stage flags use 1 for yes.|درخت کی شرائط · ✓ درست، × غلط۔ مرحلے کے لیے ۱ کا مطلب ہاں ہے۔','')
    row('Historical flags · drought is historical|تاریخی خطرات · خشک سالی تاریخی ہے', len(history['items']))
    if history['missing_inputs']:
        row('Missing tree inputs|نامکمل معلومات', ', '.join(history['missing_inputs']))
    def warning(item, when):
        path = ' · '.join(f"{p['field']} {p['observed']:g} {p['operator']} {p['threshold']} {'✓' if p['matched'] else '×'}"
                          for p in item['path'])
        row(str(when)+' · '+item['hazard']+' · '+item['severity'],path)
    for item in history['items']:
        warning(item, item['month'])
    if forecast:
        row('Open-Meteo · current forecast|موجودہ پیش گوئی', forecast['status'])
        if forecast.get('reason'):
            row('Forecast limitation|پیش گوئی کی حد',forecast['reason'])
        row('Forecast retrieved|پیش گوئی کا حصول', str(forecast.get('fetched_at') or '—'))
        for item in forecast['items']:
            warning(item,item['date'])

    section('Seasonal water & irrigation|موسمی پانی اور آبپاشی', climate+' · catalog v1')
    row('Growing months|نشوونما کے مہینے', ', '.join(map(str,months)))
    row('Catalog demand|پانی کی ضرورت', crop['water_need_mm'],'mm')
    for k,label in [('rain_mm','Typical seasonal rainfall|موسم کی اوسط بارش'),('et0_mm','Reference ET₀|حوالہ جاتی تبخیر')]:
        values = [profile.get(m,{}).get(k) for m in months]
        row(label, number(sum(values)) if None not in values else None,'mm')
    row('Rain and reference ET are not an irrigation prescription.|بارش اور تبخیر آبپاشی کی ہدایت نہیں۔','')
    if not public:
        current = linked_snapshot(field,'open_meteo')
        water = WaterSettings.objects.filter(field=field).first() or WaterSettings(field=field)
        event = WaterEvent.objects.filter(field=field).order_by('-watered_on').first()
        daily = current.payload.get('days',[]) if current and current.expires_at>now else []
        estimate = irrigation(daily,event.watered_on if event else None,local_now(field).date(),field.water_access,water.soil)
        row('Today · Open-Meteo + field log|آج · موسم اور کھیت کا ریکارڈ',estimate['status'])
        row('Estimated depletion|پانی کی تخمینی کمی',number(estimate.get('used_mm')),'mm')

    section('Rotation choices|فصلوں کی گردش', climate+' · '+run.engine_version)
    row('BFS · scored sequences|جانچے گئے سلسلے', trace['bfs'].get('scored_leaves'))
    for kind, label in [('water_saver','Water-saving|پانی کی بچت'),('soil_builder','Soil-building|مٹی کی بہتری')]:
        top = trace['heap'][kind]['top']
        ga = trace['genetic'][kind]
        row(label, ' → '.join(top[0]['crops']) if top else None)
        if top:
            row('Heap · best objective|بہترین مقصد کا اسکور',number(top[0]['score']),'/100')
            row('GA · gap to exhaustive best|بہترین نتیجے سے فرق',number(ga.get('gap_to_exhaustive')))
            chosen = next((v for v in result.get('variants',[]) if v['kind']==kind),{})
            row('Shared priorities · comparison score|مشترکہ ترجیحات کا اسکور',number(chosen.get('score')),'/100')
            row('Four-year demand|چار سال کی ضرورت',number(chosen.get('cycle_water_demand_mm')),'mm')
            row('Selected crop appearances|منتخب فصل کی تعداد',top[0]['crops'].count(slug))
    row('Each plan maximizes its own priority. Check the sequence for your chosen crop.|ہر منصوبہ اپنی ترجیح کے مطابق ہے۔ منتخب فصل کی شمولیت دیکھیں۔','')
    section('Next steps|اگلے اقدامات', 'AgroShift · E1.1', 'limited')
    if score is not None:
        risk, month = max((risk, m) for m, (_, sensitive, risk) in zip(months,scorer.evidence[slug]) if sensitive)
        if risk > 0:
            row(f"Month {month} has the highest modeled stress. Check crop protection and water availability then.|مہینہ {month} میں سب سے زیادہ دباؤ ہے۔ اس وقت فصل کے تحفظ اور پانی کی دستیابی کی جانچ کریں۔",number(risk*100),'%')
    row('Review the highest stage risk before planting.|کاشت سے پہلے سب سے زیادہ خطرے والا مرحلہ دیکھیں۔' if score is not None else
        'Refresh missing climate data before comparing crops.|فصلوں کے موازنے سے پہلے موسمی معلومات مکمل کریں۔','')
    if not soil_ok:
        row('Soil data unavailable. Obtain a local soil test.|مٹی کی معلومات دستیاب نہیں۔ مقامی جانچ کرائیں۔','')
    row('Confirm these results with a local agricultural expert.|مقامی زرعی ماہر سے نتائج کی تصدیق کرائیں۔','')
    return dict(version='E1.1', crop=slug, generated=now.isoformat(), public=public, sections=sections)
