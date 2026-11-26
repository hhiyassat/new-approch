# -*- coding: utf-8 -*-
"""مقارنة المسار الموحَّد بالمسار الحالي (المسبار الأول المحفوظ) على سورة واحدة.

الاستعمال:
    python3 compare_paths.py --tsv <quran_hafs.tsv> --sura 2 --baseline <run_dir>/certificates.jsonl --out <dir>

الخط المقارن: certificates.jsonl الناتج من run_structural.py (المسبار الحالي، لم يُحذف).
المقارنة على مستوى الكلمة: هل توجد فرضية مفتوحة؟ ومن أين تختلف النتيجتان؟
"""
import argparse, csv, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dagger_normalize import join_split_maqsura
import unified_candidates as U


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--tsv', required=True)
    ap.add_argument('--sura', type=int, default=2)
    ap.add_argument('--baseline', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    base = {}
    for line in open(a.baseline, encoding='utf-8'):
        rec = json.loads(line)
        base[rec['occurrence_id']] = rec['certificate']
    rows = []
    stats = {'words': 0, 'both_open': 0, 'both_closed': 0, 'only_unified_open': 0, 'only_baseline_open': 0}
    for line in open(a.tsv, encoding='utf-8'):
        if not line.strip():
            continue
        sura, ayah, text = line.rstrip('\n').split('\t')
        if sura != str(a.sura):
            continue
        for i, w in enumerate(join_split_maqsura(text.split()), 1):
            occ = f'{sura}:{ayah}:{i}'
            cert = base.get(occ)
            if cert is None:
                continue
            stats['words'] += 1
            cands = U.unified_candidates(w)
            u_open = [c for c in cands if c['verdict'] == 'OPEN']
            b_open = [h['hypothesis'] for h in cert['hypotheses'] if h['verdict'] == 'STRUCTURAL_OPEN']
            if u_open and b_open:
                key = 'both_open'
            elif u_open:
                key = 'only_unified_open'
            elif b_open:
                key = 'only_baseline_open'
            else:
                key = 'both_closed'
            stats[key] += 1
            rows.append({'occurrence_id': occ, 'raw': w, 'agreement': key,
                         'baseline_open': ','.join(b_open),
                         'unified_open_candidates': ' ; '.join(f"{c['id']}:{c['prefix']}|{c['remainder']}|{c['suffix']}"
                                                              for c in u_open),
                         'unified_pending': ' ; '.join(sorted({p for c in u_open for p in c['pending']}))})
    with open(os.path.join(a.out, 'comparison_words.tsv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter='\t')
        w.writeheader(); w.writerows(rows)
    with open(os.path.join(a.out, 'comparison_summary.json'), 'w', encoding='utf-8') as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
