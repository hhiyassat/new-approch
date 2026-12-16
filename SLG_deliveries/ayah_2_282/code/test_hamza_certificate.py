# -*- coding: utf-8 -*-
"""اختبارات شهادة الهمزة: أمثلة موجبة وسالبة، وإفسادات الترتيب والبقايا، وحالة التنوين المعلّقة."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hamza_certificate as H
from syllab import syllables

def test_seat_positive_examples():
    for w in ('شِئۡتُمَا', 'يُؤۡمِنُونَ', 'أُوْلَٰٓئِكَ', 'أَنۢبِئۡهُم', 'رِئَآءَ'):
        assert H.certify(w)['ok'], w

def test_no_seat_examples_untouched():
    for w in ('يَوۡمَ', 'أَنَا'):
        r = H.certify(w)
        assert r['seats'] == 0 and r['ok'], w

def test_mutation_seat_as_madd_fails():
    orig = H.build_cells
    def mutated(norm):
        cells = orig(norm)
        for c in cells:
            if 'HAMZA_SEAT_COMPOSED' in c.flags or 'HAMZA_SEAT_SEAT' in c.flags:
                c.long = 2; c.vowel = None
        return cells
    H.build_cells = mutated
    try:
        assert not H.certify('شِئۡتُمَا')['ok']
    finally:
        H.build_cells = orig

def test_mutation_reversed_order_fails():
    # إفساد الترتيب: تغطية بالمجموعة نفسها بترتيب معكوس يجب أن ترفضها الشهادة
    sy = [{'cells': [1]}, {'cells': [0]}]
    assert not H.coverage_ok(sy, 2)
    assert H.coverage_ok([{'cells': [0]}, {'cells': [1]}], 2)

def test_mutation_duplicate_or_missing_fails():
    assert not H.coverage_ok([{'cells': [0]}, {'cells': [0, 1]}], 2)
    assert not H.coverage_ok([{'cells': [0]}], 2)

def test_mutation_residue_blocks_certificate():
    # إفساد البقايا: مقاطع تغطي الترتيب الصحيح لكن مع بقايا مانعة يجب أن تُرفض
    orig = H.syllabify
    def fake(cells):
        sy, _ = orig(cells)
        return sy, [('R', 'x')]
    H.syllabify = fake
    try:
        assert not H.certify('شِئۡتُمَا')['ok']
    finally:
        H.syllabify = orig

def test_tanwin_fath_alif_is_orthographic_not_madd():
    # G05: الألف بعد تنوين الفتح ألف رسم لا مدّ (انظر test_tanwin_pending.py)
    r = syllables('رَغَدࣰا')
    assert r[1] == ['CV', 'CV', 'CV'] and r[2] == [], r

def test_tanwin_without_alif_keeps_shapes():
    assert syllables('بَشَرࣱ')[1] == ['CV', 'CV', 'CV']

if __name__ == '__main__':
    fails = 0
    for name, fn in list(globals().items()):
        if name.startswith('test_') and callable(fn):
            try:
                fn(); print('PASS', name)
            except Exception as e:
                fails += 1; print('FAIL', name, type(e).__name__, e)
    print('ALL PASS' if not fails else f'{fails} FAILED')
    sys.exit(1 if fails else 0)
    sys.exit(1 if fails else 0)
