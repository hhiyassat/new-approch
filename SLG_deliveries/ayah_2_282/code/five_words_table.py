# -*- coding: utf-8 -*-
"""جدول الكلمات الخمس: مرشحات المسار الموحّد وأحكامها وأسبابها، مع حكم المسبار المحفوظ للمقارنة."""
import csv, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unified_candidates as U
import structural_probe as P

WORDS = ['بِسْمِ', 'نَكْتُبُ', 'نَكْتُبُهُ', 'نَكْتُبُهُمَا', 'كَفَرُواْ', 'رَيْبَ']


def main(out):
    os.makedirs(out, exist_ok=True)
    rows = []
    for w in WORDS:
        base = {h['hypothesis']: h['verdict'] for h in P.certificate(w)['hypotheses']}
        for c in U.unified_candidates(w):
            rows.append({'word': w, 'candidate': c['id'], 'prefix': c['prefix'], 'remainder': c['remainder'],
                         'suffix': c['suffix'], 'unified_verdict': c['verdict'],
                         'reasons': ' | '.join(c['reasons']), 'pending': ' | '.join(c['pending']),
                         'baseline_probe_verdicts': ' ; '.join(f'{k}={v}' for k, v in base.items())})
    with open(os.path.join(out, 'five_words_table.tsv'), 'w', encoding='utf-8', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter='\t'); wr.writeheader(); wr.writerows(rows)
    return len(rows)


if __name__ == '__main__':
    print(main(sys.argv[1] if len(sys.argv) > 1 else 'out_five'))
