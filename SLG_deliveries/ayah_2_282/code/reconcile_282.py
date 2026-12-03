# -*- coding: utf-8 -*-
"""مطابقة وقوعات التحليل بوقوعات طبقة الخانات: تطابق هوية مشكولة لكل وقوع، لا عدّ فقط.
الاستعمال: python3 reconcile_282.py out/ayah_matrix.json out/slot_282.json out/reconcile_282.csv
يخرج برمز 1 عند أي عدم تطابق."""
import csv, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import word_class as W
STRIP = set('.؟!؛') | {'ۖ', 'ۗ', 'ۘ', 'ۙ', 'ۚ', 'ۛ', 'ۜ', '۝'}

matrix, slot_path, out = sys.argv[1], sys.argv[2], sys.argv[3]
map_path = sys.argv[4] if len(sys.argv) > 4 else None
map_occ = json.load(open(map_path, encoding='utf-8'))['occurrences'] if map_path else None
words = json.load(open(matrix, encoding='utf-8'))['words']
units = [u for s in json.load(open(slot_path, encoding='utf-8'))['sentences'] for u in s['units']]
rows, bad = [], 0
for i, w in enumerate(words):
    src = ''.join(c for c in w['word_original'] if c not in STRIP).rstrip()
    u = units[i] if i < len(units) else None
    slot_word = u['word'] if u else ''
    ok = bool(u) and len(units) == len(words) and W.vid(src) == W.vid(slot_word)
    if map_occ is not None:
        m = map_occ[i] if i < len(map_occ) else None
        ok = ok and bool(m) and W.vid(''.join(c for c in m['emitted'] if c not in STRIP).rstrip()) == W.vid(slot_word) and len(map_occ) == len(words)
    bad += 0 if ok else 1
    rows.append({'occurrence_id': w['occurrence_id'], 'analysis_word': w['word_original'],
                 'slot_word': slot_word, 'slot_index': i, 'identity_match': ok})
with open(out, 'w', encoding='utf-8', newline='') as f:
    wr = csv.DictWriter(f, fieldnames=list(rows[0]))
    wr.writeheader(); wr.writerows(rows)
print('occurrences', len(words), 'slot_units', len(units), 'identity_mismatches', bad)
sys.exit(1 if bad or len(words) != len(units) or (map_occ is not None and len(map_occ) != len(words)) else 0)
