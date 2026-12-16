# -*- coding: utf-8 -*-
"""اختبار حالة التنوين بالفتح مع الألف في طبقة التقطيع: معلّقة لا مرخّصة (SLG)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_tanwin_fath_alif_is_orthographic_not_madd():
    # G05: الألف بعد تنوين الفتح ألف رسم لا مدّ: لا PENDING ولا VV
    from syllab import syllables
    r = syllables('رَغَدࣰا')
    assert r[1] == ['CV', 'CV', 'CV'] and r[2] == [], r

def test_tanwin_without_alif_keeps_shapes():
    from syllab import syllables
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
