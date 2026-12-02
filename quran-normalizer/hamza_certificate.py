# -*- coding: utf-8 -*-
"""شهادة الهمزة على نبرة من المصدر: لكل كرسي، الرسم في الصيغة المطبّعة، وخلية الصامت ء بلا مدّ،
وتغطية المقاطع للخلايا بترتيبها دون فقد أو تكرار. قراءة فقط."""
import copy
import unicodedata
from gate import build_cells, syllabify
from dagger_normalize import normalize
from collections import Counter

SEAT = ('ئ', 'ؤ')

def seat_positions(norm):
    # الكرسي: ئ/ؤ المركّبتان، أو ي/و تتبعها علامة الهمزة U+0654 قبل حرف آخر
    out = []
    for i, c in enumerate(norm):
        if c in SEAT:
            out.append(i)
        elif c in ('ي', 'و'):
            j = i + 1
            while j < len(norm) and unicodedata.category(norm[j]) == 'Mn':
                if norm[j] == '\u0654':            # علامة الهمزة لهذا الحرف نفسه فقط
                    out.append(i)
                    break
                j += 1
    return out

def certify(raw):
    norm = normalize(raw, counts=Counter(), mushaf=True)
    try:
        cells = build_cells(norm)
    except ValueError as e:
        return {'raw': raw, 'norm': norm, 'seats': 0, 'ok': False, 'problems': [f'البوابة ترفض الصيغة المطبّعة: {str(e)[:60]}']}
    seats = seat_positions(norm)
    problems = []
    seat_cells = [c for c in cells if 'HAMZA_SEAT_COMPOSED' in c.flags or 'HAMZA_SEAT_SEAT' in c.flags]
    if len(seat_cells) != len(seats):
        problems.append(f'عدد خلايا الكرسي {len(seat_cells)} ≠ عدد الرسوم {len(seats)}')
    for c in seat_cells:
        s, e = c.span
        if not any(ch in SEAT or ch == '\u0654' for ch in norm[s:e]):
            problems.append(f'الخلية {c.idx} لا يحمل رسم الهمزة في {norm[s:e]!r}')
        if c.carrier != 'ء':
            problems.append(f'الخلية {c.idx} صامتها {c.carrier!r} لا ء')
        if c.long and c.vowel is None:
            problems.append(f'الخلية {c.idx} الساكنة (الهمزة الصامت) صارت مدًّا')   # المدّ على حركة لها مسموح
    # هوية الهمزات: ما في المطبّع من ء والكراسي (ئ/ؤ) يجب أن يساوي ما في الخام من ء والكراسي
    raw_h = raw_hamza_count(raw) + seat_count_raw(raw)
    norm_h = norm.count('\u0621') + sum(norm.count(c) for c in SEAT)
    if norm_h != raw_h:
        problems.append(f'هوية الهمزات تغيّرت: خام={raw_h} مطبّع={norm_h} (إنشاء صامت أو فقده)')
    sy, bad = syllabify(copy.deepcopy(cells))
    if bad:
        problems.append(f'بقايا في التقطيع تمنع الشهادة: {bad[:1]}')
    if not coverage_ok(sy, len(cells)):
        problems.append('المقاطع لا تغطي الخلايا بترتيبها دون فقد أو تكرار')
    return {'raw': raw, 'norm': norm, 'seats': len(seat_cells), 'ok': not problems, 'problems': problems}


def raw_hamza_count(raw):
    """الهمزات الصامتة المكتوبة في الخام: ء، وأ/إ (حاملتان للهمزة)، وا+ٔ، وآ في أول الكلمة فقط (الوسط مدّ)."""
    n = raw.count('\u0621') + raw.count('\u0623') + raw.count('\u0625')
    for i, c in enumerate(raw):
        if c == '\u0627':                      # ا وعلامات الهمزة على حرفه (بعد الحركات)
            j = i + 1
            while j < len(raw) and unicodedata.category(raw[j]) == 'Mn':
                if raw[j] == '\u0654':
                    n += 1
                    break
                j += 1
    if raw[:1] == '\u0622':
        n += 1
    return n


def seat_count_raw(raw):
    n = 0
    for i, c in enumerate(raw):
        if c in SEAT:
            n += 1
        elif c in ('ي', 'و'):
            j = i + 1
            while j < len(raw) and unicodedata.category(raw[j]) == 'Mn':
                if raw[j] == '\u0654':
                    n += 1
                    break
                j += 1
    return n


def coverage_ok(sy, n):
    """ترتيب الخلايا نفسه: ما تغطيه المقاطع بالتسلسل يساوي 0..n-1 تمامًا."""
    seq = [i for x in sy for i in x['cells']]
    return seq == list(range(n))

if __name__ == '__main__':
    import sys
    for w in sys.argv[1:]:
        r = certify(w)
        print(r['raw'], r['norm'], 'OK' if r['ok'] else r['problems'])
