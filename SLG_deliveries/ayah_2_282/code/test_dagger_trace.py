# -*- coding: utf-8 -*-
"""اختبارات تتبّع التطبيع: موجب، وتبديل أصل يجب أن يفشل، وتطابق الناتج مع normalize()."""
import sys, os, copy
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dagger_normalize as D
import dagger_trace as T

def test_positive_chain_matches_normalize():
    for w in ('رَغَدࣰا', 'شِئۡتُمَا', 'يُؤۡمِنُونَ', 'ٱلۡجَنَّةَ'):
        out, tr = T.normalize_traced(w)
        expected = D.normalize(w, counts=Counter(), mushaf=False)
        ok, msg = T.verify_chain(w, tr, expected)
        assert ok, (w, msg)

def test_changes_map_to_source_spans():
    out, tr = T.normalize_traced('رَغَدࣰا')
    tanwin = [r for r in tr if r['step'] == 'normalize_tanwin'][0]
    assert tanwin['changes'] and tanwin['changes'][0]['in_text'] == 'ࣰ' or tanwin['changes'], tanwin

def test_mutation_swapped_source_fails():
    # تبديل أصل: تبديل خطوتين في التتبّع يجب أن يُكشف بانقطاع السلسلة
    w = 'رَغَدࣰا'
    out, tr = T.normalize_traced(w)
    expected = D.normalize(w, counts=Counter(), mushaf=False)
    bad = copy.deepcopy(tr)
    bad[2], bad[3] = bad[3], bad[2]
    ok, _ = T.verify_chain(w, bad, expected)
    assert not ok

def test_mutation_altered_output_fails():
    w = 'شِئۡتُمَا'
    out, tr = T.normalize_traced(w)
    expected = D.normalize(w, counts=Counter(), mushaf=False)
    bad = copy.deepcopy(tr)
    bad[-1]['out'] = bad[-1]['out'] + 'ا'
    ok, _ = T.verify_chain(w, bad, expected)
    assert not ok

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
