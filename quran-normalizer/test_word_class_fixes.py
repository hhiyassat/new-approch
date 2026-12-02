# -*- coding: utf-8 -*-
"""إصلاحات التصنيف: التنوين يسمي الاسم قبل المطابقة المجردة، والمطابقة المجردة لا تخلط كَأَنَّ بكَانَ."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import word_class as W


def test_tanwin_noun_not_matched_to_particle():
    c = W.classify('أَجَلࣲ')          # موجود في 2:282؛ كان يطابق أَجَلْ حرف الجواب
    assert c['class'] == 'اسم' and c['evidence'].startswith('TANWIN'), c


def test_bare_match_does_not_decide_class():
    import word_class as W2
    assert W2.vid('كَأَنَّ') != W2.vid('كَانَ')


def test_kana_not_mislabeled_as_particle():
    c = W.classify('كَانَ')           # كان يطابق كَأَنَّ بالمجرد؛ الآن لا يُصنّف حرفًا
    assert c['class'] != 'حرف', c


def test_positive_particle_still_classified():
    assert W.classify('فِي')['class'] == 'حرف'


if __name__ == '__main__':
    fails = 0
    for name, fn in list(globals().items()):
        if name.startswith('test_') and callable(fn):
            try:
                fn(); print('PASS', name)
            except Exception as e:
                fails += 1; print('FAIL', name, type(e).__name__, str(e)[:200])
    print('ALL PASS' if not fails else f'{fails} FAILED')
    sys.exit(1 if fails else 0)
