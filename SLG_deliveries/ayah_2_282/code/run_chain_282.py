# -*- coding: utf-8 -*-
"""فحص سلسلة الأصل لآية 2:282 من المدخل إلى المخرج، ومعه اختبار الإفساد على كل وقوع.
الاستعمال: python3 run_chain_282.py <quran_hafs_input.tsv> <out_dir>
يخرج 1 إذا: فشل أي وقوع في الفحص، أو لم يُكشف إفساد، أو لم تُمرّ الحالات الثابتة."""
import csv, json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import source_chain as S
import test_cell_stability as TS

tsv, out = sys.argv[1], sys.argv[2]
text = next(r[2] for r in csv.reader(open(tsv, encoding='utf-8'), delimiter='\t') if len(r) >= 3 and r[0] == '2' and r[1] == '282')
chains = S.build(text)

checks, fails = [], 0
for c in chains:
    rs = S.check(c, text)
    fails += 1 if rs else 0
    checks.append({'occurrence_id': c['occurrence_id'], 'pass': not rs, 'reasons': rs})

mut_summary = {}
undetected = []
for c in chains:
    for name, m in S.mutations(c).items():
        detected = bool(S.check(m, text))
        mut_summary.setdefault(name, [0, 0])
        mut_summary[name][0 if detected else 1] += 1
        if not detected:
            undetected.append((c['occurrence_id'], name))
    # إفساد على الخام: إسقاط جزء، وتغيير مصدر
    if len(c['raw']) > 1:
        m = dict(c, raw=c['raw'][1:])
    else:
        m = dict(c, raw=[])
    mut_summary.setdefault('raw_drop_part', [0, 0])
    mut_summary['raw_drop_part'][0 if S.check(m, text) else 1] += 1
    m2 = dict(c, raw=[dict(c['raw'][0], source=c['raw'][0]['source'] + 'ـ')] + c['raw'][1:]) if c['raw'] else c
    mut_summary.setdefault('raw_source_change', [0, 0])
    mut_summary['raw_source_change'][0 if S.check(m2, text) else 1] += 1

stab = TS.run()
stab_fail = [r for r in stab if not r['pass']]

os.makedirs(out, exist_ok=True)
json.dump({'ayah': '2:282', 'occurrences': chains}, open(os.path.join(out, 'source_chain_282.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump({'checks': checks, 'failed_occurrences': fails, 'total': len(chains)}, open(os.path.join(out, 'chain_checks_282.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump({'mutations': {k: {'detected': v[0], 'undetected': v[1]} for k, v in mut_summary.items()},
           'undetected': undetected}, open(os.path.join(out, 'chain_mutations_282.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(stab, open(os.path.join(out, 'cell_stability_282.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
S.write_rows(chains, os.path.join(out, 'source_chain_282.csv'))

mut_bad = sum(v[1] for v in mut_summary.values())
import html as _h
def _e(x): return _h.escape(str(x))
rows=[]
for c, k in zip(chains, checks):
    so=' ; '.join(f"{l['char']}@{l['nf_pos']}={l['class']}" for l in c['links'] if l['status']=='SOURCE_ONLY')
    ops=', '.join(p['op'] for p in c['raw'])
    rows.append('<tr><td>%s</td><td>%s</td><td dir="rtl">%s</td><td dir="rtl">%s</td><td>%d</td><td>%d</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
        _e(c['occurrence_id']), _e(ops), _e(c['emitted']), _e(c['nfc']['nf']), len(c['cells']),
        sum(1 for l in c['links'] if l['status']=='COMPONENT'), _e(so), 'PASS' if k['pass'] else 'FAIL: '+_e(', '.join(k['reasons'])),
        _e(' '.join(c['identity_side_channel']['rules']) or '-')))
mut_rows=''.join('<tr><td>%s</td><td>%d</td><td>%d</td></tr>' % (_e(k), v[0], v[1]) for k, v in sorted(mut_summary.items()))
st_rows=''.join('<tr><td>%s</td><td dir="rtl">%s</td><td dir="rtl">%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (_e(r['case']), _e(r['a']), _e(r['b']), _e(r['expected']), _e(r['observed']), _e(r['state'])) for r in stab)
page = ('<!doctype html><html dir="rtl" lang="ar"><head><meta charset="utf-8"><title>سلسلة الأصل 2:282</title>'
        '<style>body{font-family:sans-serif}table{border-collapse:collapse}td,th{border:1px solid #999;padding:3px 6px;font-size:13px}</style></head><body>'
        '<h1>سلسلة الأصل لآية 2:282: الخام ← الفصل والدمج ← NFC ← الخلايا</h1>'
        '<p>الوقوعات: %d، ناجح: %d. الإفساد: %s. الثبات: %d فشل من %d.</p>'
        '<h2>الوقوعات</h2><table><tr><th>المعرّف</th><th>عمليات الدمج</th><th>بعد الدمج</th><th>NFC</th><th>الخلايا</th><th>مربوطة بالخلايا</th><th>SOURCE_ONLY</th><th>الفحص</th><th>تحويلات الهوية (جانب مستقل)</th></tr>%s</table>'
        '<h2>اختبار الإفساد</h2><table><tr><th>نوع الإفساد</th><th>مكشوف</th><th>غير مكشوف</th></tr>%s</table>'
        '<h2>ثبات الخلايا</h2><table><tr><th>الحالة</th><th>A</th><th>B</th><th>المتوقع</th><th>المرصود</th><th>التفسير</th></tr>%s</table>'
        '</body></html>') % (len(chains), len(chains)-fails, 'كل الإفسادات مكشوفة' if not mut_bad else f'{mut_bad} غير مكشوف', len(stab_fail), len(stab), ''.join(rows), mut_rows, st_rows)
open(os.path.join(out, 'chain_282.html'), 'w', encoding='utf-8').write(page)

print('chain occurrences', len(chains), 'failed', fails, '| mutations undetected', mut_bad,
      '| stability failed', len(stab_fail))
for k, v in sorted(mut_summary.items()):
    print('  mutation', k, 'detected', v[0], 'of', v[0] + v[1])
sys.exit(1 if (fails or mut_bad or stab_fail) else 0)
