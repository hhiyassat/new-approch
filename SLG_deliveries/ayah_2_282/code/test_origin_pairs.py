# -*- coding: utf-8 -*-
"""أمانة الأصل: كل محرف ناتج يجب أن يرجع إلى محرف مصدر يطابق تحويله، لا إلى موضع آخر بنص ناتج متطابق."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from collections import Counter
import dagger_normalize as D

def verify_origin(text_in, pairs_out):
    """يرفض الأصل إذا لم يطابق محرف الخرج التحويل المسموح من محرف الدخل عند ذلك الأصل."""
    for ch, o in pairs_out:
        if not (0 <= o < len(text_in)):
            return False, 'أصل خارج النص'
        src = text_in[o]
        expect = D.TANWIN_TO_VOWEL.get(src, src)
        if ch != expect:
            return False, f'الأصل {o} يعطي {src!r} لا {ch!r}'
    return True, 'ok'

def _pairs(text):
    return D.normalize_tanwin_pairs([(c, i) for i, c in enumerate(text)], Counter())

def test_positive_origins_verify():
    t = 'رَغَدࣰا'
    ok, msg = verify_origin(t, _pairs(t))
    assert ok, msg

def test_swapped_origin_with_same_text_is_rejected():
    t = 'رَغَدࣰا'
    good = _pairs(t)
    # نفس النص الناتج، لكن أصول المحرفين الأخيرين مبدّلة: يجب أن يرفضها الفاحص
    sw = list(good)
    (c1, o1), (c2, o2) = sw[-2], sw[-1]
    sw[-2], sw[-1] = (c1, o2), (c2, o1)
    assert ''.join(c for c, _ in sw) == ''.join(c for c, _ in good)
    ok, _ = verify_origin(t, sw)
    assert not ok

def test_output_text_unchanged_by_pairs_execution():
    t = 'رَغَدࣰا'
    assert ''.join(c for c, _ in _pairs(t)) == D.normalize_tanwin(t, Counter())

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
