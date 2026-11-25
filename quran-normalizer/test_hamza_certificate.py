# -*- coding: utf-8 -*-
"""اختبارات شهادة الهمزة من المصدر، وحالة التنوين المعلّقة في التقطيع."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hamza_certificate import certify
from syllab import syllables

def test_seat_positive_examples():
    for w in ('شِئۡتُمَا', 'يُؤۡمِنُونَ', 'أُوْلَٰٓئِكَ', 'أَنۢبِئۡهُم', 'رِئَآءَ'):
        assert certify(w)['ok'], w

def test_no_seat_examples_untouched():
    for w in ('يَوۡمَ', 'أَنَا'):
        assert certify(w)['seats'] == 0 and certify(w)['ok'], w

def test_shiatum_is_cvc_not_madd():
    r = certify('شِئۡتُمَا')
    assert r['norm'] == 'شِئْتُمَا' and r['ok']

def test_mutation_seat_as_madd_fails():
    # إفساد: لو صار الكرسي الساكن مدًّا تفشل الشهادة
    from gate import build_cells
    import hamza_certificate as H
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

def test_tanwin_fath_alif_is_undecided_in_syllabifier():
    bad = syllables('رَغَدࣰا')[2]
    assert bad and bad[0][1] == 'TANWIN_FATH_ALIF' and syllables('رَغَدࣰا')[1] == []

def test_tanwin_without_alif_keeps_shapes():
    sh = syllables('بَشَرࣱ')[1]
    assert sh == ['CV', 'CV', 'CV']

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
