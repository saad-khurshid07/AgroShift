"""Verify deployed WOFF2 glyphs and joined samples. Run from repo root with fontTools, Brotli and uharfbuzz."""
from pathlib import Path
from io import BytesIO
import re
import uharfbuzz as hb
from fontTools.ttLib import TTFont

def read_font(name):
    path, = Path('frontend/public/fonts').glob(name+'-*.woff2')
    font = TTFont(path)
    cmap = font.getBestCmap()
    plain = BytesIO()
    font.flavor = None
    font.save(plain)
    return cmap, hb.Font(hb.Face(plain.getvalue()))

def shape(font, text, lang):
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    buffer.language = lang
    hb.shape(font, buffer, {'tnum':True})
    assert all(g.codepoint for g in buffer.glyph_infos), (lang, text)
    return sum(p.x_advance for p in buffer.glyph_positions)

latin = read_font('manrope')
display = read_font('fraunces')
arabic = read_font('noto-sans-arabic')
nastaliq = read_font('noto-nastaliq-urdu')
sheet = Path('docs/font-test.html').read_text(encoding='utf8')
rows = re.findall(r'<div lang="([^"]+)"[^>]*>(.*?)</div>', sheet, re.S)
assert len(rows)==7
for lang, section in rows:
    text = re.sub('<[^>]+>', '', section)
    letters = set(c for c in text if not c.isspace())
    for cp in map(ord,letters):
        assert cp in (arabic if cp>=0x600 else latin)[0], (lang,hex(cp))
    for phrase in re.findall(r'[\u0600-\u06ff\u0750-\u077f]+|[A-Za-z0-9]+',text):
        shape((arabic if ord(phrase[0])>=0x600 else latin)[1], phrase,lang)
    if lang=='ur':
        for phrase in re.findall(r'[\u0600-\u06ff]+',section.split('</p>')[0]):
            shape(nastaliq[1],phrase,lang)
    print(lang,len(letters),'distinct non-space characters OK')
shape(display[1],'ABCDEFGHIJKLMNOPQRSTUVWXYZ abcdefghijklmnopqrstuvwxyz','en')
for digits,face in [('0123456789',latin),('۰۱۲۳۴۵۶۷۸۹',arabic),('٠١٢٣٤٥٦٧٨٩',arabic)]:
    widths={shape(face[1],digit,'en') for digit in digits}
    print('Digit advances',widths)
    assert len(widths)==1

# Cover regional variants beyond the examples on the sheet.
from unicodedata import category
letters = [chr(cp) for r in (range(0x600,0x700),range(0x750,0x780))
           for cp in r if category(chr(cp)).startswith('L')]
for letter in letters:
    assert ord(letter) in arabic[0], hex(ord(letter))
    shape(arabic[1], 'ب'+letter+'ب', 'ur')
print(len(letters), 'Arabic and Arabic Supplement letters in joining context OK')
