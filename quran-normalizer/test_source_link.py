# -*- coding: utf-8 -*-
"""فحص ارتباط المصدر بالخلايا (A03): موجب، وإفساد بالإسقاط والتبديل والتكرار، وسجل نسخ فقط."""
import copy, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import source_link as S

W = 'كَتَبَ'


def test_positive_reference_record_passes():
    ok, why = S.check_link(W, S.expected_record(W))
    assert ok, why


def test_mutation_drop_fails():
    rec = S.expected_record(W)
    del rec[2]
    assert not S.check_link(W, rec)[0]


def test_mutation_swap_fails():
    rec = copy.deepcopy(S.expected_record(W))
    rec[0], rec[2] = rec[2], rec[0]
    assert not S.check_link(W, rec)[0]


def test_mutation_duplicate_fails():
    rec = S.expected_record(W)
    rec.insert(1, dict(rec[0]))
    assert not S.check_link(W, rec)[0]


def test_copy_only_record_fails():
    # إعادة نسخ النص دون ربط بخلية: يجب ألا تنجح
    rec = [{'pos': i, 'char': c, 'status': 'SOURCE_ONLY', 'class': 'NON_CELL_MARK'} for i, c in enumerate(W)]
    ok, why = S.check_link(W, rec)
    assert not ok and 'NO_CELL_LINKED_COPY_ONLY' in why, why


def test_undeclared_source_only_class_fails():
    rec = S.expected_record(W)
    rec[1] = dict(rec[1], status='SOURCE_ONLY', class_='x')
    rec[1].pop('cell', None)
    rec[1]['class'] = 'FREE_TEXT'
    ok, why = S.check_link(W, rec)
    assert not ok and 'UNDECLARED_SOURCE_ONLY_CLASS' in why, why


def test_cell_reference_out_of_range_fails():
    rec = S.expected_record(W)
    rec[0]['cell'] = 99
    assert 'CELL_REF_OUT_OF_RANGE' in S.check_link(W, rec)[1]


def test_unsupported_glyph_is_not_passed():
    ok, why = S.check_link('مِاْئَةَ', [])
    assert not ok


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
