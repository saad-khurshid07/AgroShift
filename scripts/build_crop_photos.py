"""Build the licensed timeline from an unpacked AgroShift Android reference."""
from pathlib import Path
import json
import re
import sys
from PIL import Image

root = Path(__file__).resolve().parents[1]
mobile = Path(sys.argv[1])
drawables = mobile / 'core-ui/src/main/res/drawable-nodpi'
out = root / 'frontend/src/assets/crops'
table = (mobile / 'docs/Image Credits.md').read_text(encoding='utf8')
photos = (mobile / 'core-ui/src/main/java/com/agroshift/core/ui/CropPhotos.java').read_text(encoding='utf8')
catalog = json.loads((root / 'data/seeds/v1/crops.json').read_text(encoding='utf8'))
android = (mobile / 'core-domain/src/main/java/com/agroshift/core/domain/engine/Crop.java').read_text(encoding='utf8')
for crop in catalog:
    block = android.split('new Crop("' + crop['slug'] + '",', 1)[1].split('new Crop("', 1)[0]
    bounds = re.search(r'new CropCalendar\((\d+), (\d+)', block)
    assert tuple(map(int, bounds.groups())) == (crop['sow_month'], crop['harvest_month']), crop['slug']
    stages = re.findall(r'GrowthStage.of\("(\w+)", (\d+), (\d+)', block)
    assert stages == [(s['key'], str(s['start_month_offset']), str(s['end_month_offset']))
                      for s in crop['stages']], crop['slug']
credits = {}
for line in table.splitlines():
    if '`crop_' not in line:
        continue
    title, author, license_link, source, used = [s.strip() for s in line.split('|')[1:-1]]
    license_name, license_url = re.fullmatch(r'\[(.*?)\]\((https://creativecommons.org/[^)]+)\)', license_link).groups()
    url = re.fullmatch(r'\[Source\]\((https://commons.wikimedia.org/[^)]+)\)', source)[1]
    credits[used.strip('`')] = dict(title=title, author=author, license=license_name, licenseUrl=license_url, source=url)
assert len(credits) == 61
manifest = {}
rows = []
for crop in catalog:
    slug = crop['slug']
    path = out / slug
    path.mkdir(parents=True, exist_ok=True)
    names = re.findall(r'R\.drawable\.(crop_' + slug + r'_\d+)\b', photos)
    assert names == [f'crop_{slug}_{i}' for i in range(len(names))] and len(names) in (5, 6)
    start, end = crop['sow_month'], crop['harvest_month']
    length = (end - start) % 12 or 12
    months, images = [], []
    for offset in range(length):
        matches = [s for s in crop['stages'] if s['start_month_offset'] <= offset < s['end_month_offset']]
        stage = max(matches, key=lambda s:len(s['hazards']))
        # CropJourney.of followed by CropStage.index (Java round for positive numbers).
        index = int((offset + 1) / length * (len(names) - 1) + .5)
        months.append(dict(month=(start - 1 + offset) % 12 + 1, stage=stage['key'], photo=index))
    for index, name in enumerate(names):
        info = credits[name]
        original = name + '.webp'
        # Keep extra frames in Android order, grouped with the next monthly frame.
        group = [m for m in months if m['photo'] == index] or [next(m for m in months if m['photo'] > index)]
        small, large = name + '-420.webp', name + '-840.webp'
        with Image.open(drawables / original) as im:
            assert im.size == (840, 525)
            for width, filename in [(420, small), (840, large)]:
                im.resize((width, round(width * 525 / 840)), Image.Resampling.LANCZOS).save(
                    path / filename, 'WEBP', quality=79, method=5)
            color = '#%02x%02x%02x' % im.convert('RGB').resize((1, 1)).getpixel((0, 0))
        images.append(dict(original=original, order=index+1, startMonth=group[0]['month'],
                           endMonth=group[-1]['month'], stages=list(dict.fromkeys(m['stage'] for m in group)),
                           supplementary=group[0]['photo'] != index, small=small, large=large, color=color, **info))
        rows.append(f"| `{original}` | [{info['title']}]({info['source']}) | {info['author']} | [{info['license']}]({info['licenseUrl']}) |")
    manifest[slug] = dict(sow=start, harvest=end, months=months, photos=images)
assert len(rows) == 61
(out / 'crop-stages.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n',encoding='utf8')
credit_file = root / 'docs/CREDITS.md'
heading = '## Round 3 crop photography'
intro = credit_file.read_text(encoding='utf8').split(heading)[0].rstrip()
intro = intro.replace('Crop Guide uses a narrow wheat crop only when wheat is selected.', 'The Guide now uses the stage photographs below.')
credit_file.write_text(intro + '\n\n' + heading + """

Android origin for every row is `core-ui/src/main/res/drawable-nodpi/<original>` in agroshift_ai, ordered by CropPhotos.java. Titles, authors, Wikimedia Commons links and license versions come from the supplied Android docs/Image Credits.md. The Android team cropped, resized, color-adjusted and converted the sources. The web edition resizes and recompresses those WebPs at 420 and 840 pixels, with responsive cropping during display. Each derivative retains the indicated license including ShareAlike where applicable. No masks or generated imagery. Illustrations may come from different fields and countries. Their positions reflect app progress, not independently verified growth observations.

| Original | Title and source | Creator | License |
|---|---|---|---|
""" + '\n'.join(rows) + '\n', encoding='utf8')
print(len(rows), 'credited images')
