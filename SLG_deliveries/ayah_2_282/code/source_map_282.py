# -*- coding: utf-8 -*-
"""خريطة الأصل لآية 2:282 + فحص التغطية. الاستعمال: python3 source_map_282.py <tsv> <out_dir>
يخرج برمز 1 إن فشل الفحص."""
import csv, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import source_map as SM
import dagger_normalize as D

tsv, out = sys.argv[1], sys.argv[2]
text = next(r[2] for r in csv.reader(open(tsv, encoding='utf-8'), delimiter='\t') if len(r) >= 3 and r[0] == '2' and r[1] == '282')
occ, _ = SM.trace(text)
ok, why = SM.validate(text, occ)
same_as_join = SM.emitted_words(occ) == D.join_split_maqsura(text.split())
rec = {'ayah': '2:282', 'ops_declared': SM.OPS, 'valid': ok, 'reasons': why[:20],
       'equals_join_output': same_as_join, 'occurrences': []}
for n, o in enumerate(occ, 1):
    rec['occurrences'].append({'occurrence_id': f'2:282:{n}', 'emitted': ''.join(p['emitted'] for p in o['parts']),
                               'parts': o['parts'], 'dropped': o['dropped']})
with open(os.path.join(out, 'source_map_282.json'), 'w', encoding='utf-8') as f:
    json.dump(rec, f, ensure_ascii=False, indent=1)
print('source_map valid=%s equals_join=%s occurrences=%d' % (ok, same_as_join, len(occ)))
sys.exit(0 if ok and same_as_join else 1)
