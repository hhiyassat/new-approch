# -*- coding: utf-8 -*-
"""هندسة الخانات لآية 2:282: تشغيل slot_geometry على نص الآية المشكول، وإلحاق قسم HTML ومخرج JSON.
الاستعمال: python3 slot_282.py <quran_hafs_input.tsv> <out_dir>"""
import csv, html, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import slot_geometry as G

tsv, out = sys.argv[1], sys.argv[2]
text = next(r[2] for r in csv.reader(open(tsv, encoding='utf-8'), delimiter='\t') if len(r) >= 3 and r[0] == '2' and r[1] == '282')
# نفس التقسيم الذي يستعمله التحليل: الكلمات بعد الدمج (join_split_maqsura)، لا المقسّم الخام
import source_map as SM
occ_, _ = SM.trace(text)
STOPS = set(G.STOP_MARKS) | set(G.SENT_END)
words, transferred = [], []
for o in occ_:
    words.append(''.join(p['emitted'] for p in o['parts']))
    for d in o['dropped']:
        # علامة وقف على لفظة مُسقطة (اۚ) لا تضيع: تُنقل إلى الوقوع السابق لتبقى حدًا للجملة
        marks = ''.join(c for c in d['source'] if c in STOPS)
        if marks:
            words[-1] = words[-1] + marks
            transferred.append({'dropped_token': d['source'], 'mark_moved_to': f'2:282:{len(words)}'})
text = ' '.join(words)
paras = G.read_text(text)

data, rows = [], []
for pk, sents in paras.items():
    for s in sents:
        units = [{k: u[k] for k in ('index', 'word', 'class', 'evidence', 'shape_ok', 'shape_reason', 'shapes')} for u in s.units]
        data.append({'paragraph': pk, 'sentence': s.idx, 'status': s.status, 'units': units,
                     'slots': s.slots, 'pending': s.pending, 'transitions': s.transitions})
        rows.append(s)

with open(os.path.join(out, 'slot_282.json'), 'w', encoding='utf-8') as f:
    json.dump({'ayah': '2:282', 'text': text, 'sentences': data, 'marks_transferred': transferred}, f, ensure_ascii=False, indent=1)

def esc(x): return html.escape(str(x))
parts = ['<section dir="rtl" id="slot-geometry"><h2>هندسة الخانات (2:282)</h2>',
         '<p>كل ملء أو فتح أو بقاء خانة مفتوحة له قاعدة ومصدر وحكم. الجملة تشبع فقط إذا لم تبق خانة مفتوحة. LICENSED = 0.</p>']
for d in data:
    parts.append('<h3>جملة %s — %s</h3>' % (esc(d['sentence']), esc(d['status'])))
    parts.append('<table border="1"><tr><th>#</th><th>الكلمة</th><th>الصنف</th><th>الدليل</th><th>المقاطع/السبب</th></tr>')
    for u in d['units']:
        parts.append('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
            esc(u['index']), esc(u['word']), esc(u['class']), esc(u['evidence']),
            esc(' '.join(u['shapes']) + ' | ' + u['shape_reason'])))
    parts.append('</table>')
    if d['slots']:
        parts.append('<p>الخانات: ' + '؛ '.join('%s=%s(%s)' % (esc(x['kind']), esc(x['occupant']), esc(x['id'])) for x in d['slots']) + '</p>')
    if d['pending']:
        parts.append('<p>معلّق: ' + '؛ '.join(esc(p['reason']) for p in d['pending']) + '</p>')
parts.append('</section>')
section = '\n'.join(parts)

hp = os.path.join(out, 'ayah_282.html')
page = open(hp, encoding='utf-8').read()
marker = '<section dir="rtl" id="slot-geometry">'
if marker in page:
    page = page[:page.index(marker)] + section + '\n</body></html>\n' if '</html>' in page else page[:page.index(marker)] + section
elif '</body>' in page:
    page = page.replace('</body>', section + '\n</body>', 1)
else:
    page += section
open(hp, 'w', encoding='utf-8').write(page)
print('slot sentences:', len(data), {d['status'] for d in data})

# حدود الجمل: كل انتقال مع علامته وسببه (A21)
import csv as _csv
_rows = []
for k, d in enumerate(data):
    if not d['units']:
        continue
    last = d['units'][-1]
    _w = words[last['index']] if last['index'] < len(words) else ''
    _mark = ''.join(c for c in _w if c in STOPS)
    _rows.append({'sentence_no': k + 1, 'closing_unit_index': last['index'],
                  'occurrence_id': '2:282:%d' % (last['index'] + 1),
                  'closing_mark': ' '.join('U+%04X' % ord(c) for c in _mark) if _mark else 'NONE_OPEN_END',
                  'status': d['status'],
                  'reason': 'STOP_MARK' if _mark else 'TEXT_END_NO_MARK'})
with open(os.path.join(out, 'boundaries_282.csv'), 'w', encoding='utf-8', newline='') as _f:
    _wr = _csv.DictWriter(_f, fieldnames=list(_rows[0])); _wr.writeheader(); _wr.writerows(_rows)
print('boundaries', len(_rows), sum(1 for r in _rows if r['reason'] == 'STOP_MARK'), 'closed_by_mark')
