# -*- coding: utf-8 -*-
"""قياس الهمزة على نبرة على القرآن: لكل وقوع (سورة:آية:ترتيب) الخام والمطبّع والشهادة وسبب الإخفاق إن وُجد.
الاستعمال: python3 measure_hamza.py <quran_hafs.tsv> <out.tsv>"""
import sys, csv, collections
import dagger_normalize as DN
from hamza_certificate import certify

def main(src, out):
    rows, stat = [], collections.Counter()
    with open(src, encoding='utf-8') as f:
        for rec in csv.reader(f, delimiter='\t'):
            if len(rec) < 3 or not rec[0].isdigit():
                continue
            for pos, w in enumerate(DN.join_split_maqsura(rec[2].split()), 1):
                if DN.is_divine(w):
                    continue
                if not any(c in w for c in ('ٔ', 'ئ', 'ؤ')):
                    continue
                occ = f'{rec[0]}:{rec[1]}:{pos}'
                try:
                    r = certify(w)
                    ok, norm, seats, prob = r['ok'], r['norm'], r['seats'], ' | '.join(r['problems'])
                except Exception as e:
                    ok, norm, seats, prob = False, '', 0, 'ERR ' + str(e)[:80]
                stat['ok' if ok else 'fail'] += 1
                rows.append([occ, w, norm, seats, 'OK' if ok else 'FAIL', prob])
    with open(out, 'w', encoding='utf-8', newline='') as f:
        wr = csv.writer(f, delimiter='\t')
        wr.writerow(['occurrence_id', 'raw', 'normalized', 'seats', 'certificate', 'problems'])
        wr.writerows(rows)
    print(f'seat occurrences: {len(rows)} | ok: {stat["ok"]} | fail: {stat["fail"]}')
    return 0 if stat['fail'] == 0 else 1

if __name__ == '__main__':
    sys.exit(main(sys.argv[1], sys.argv[2]))
