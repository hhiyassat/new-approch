# -*- coding: utf-8 -*-
"""خريطة الأصل: موجب على آية 2:282، وإفساد بالإسقاط والتبديل والتكرار والتغيير الخفي والعملية غير المعلنة."""
import copy, csv, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import source_map as SM
import dagger_normalize as D

HERE = os.path.dirname(os.path.abspath(__file__))
TSV = os.environ.get('QURAN_TSV', '/home/user/SLG_deliveries/ayah_2_282/resources/quran_hafs_input.tsv')


def _text():
    rows = [r for r in csv.reader(open(TSV, encoding='utf-8'), delimiter='\t') if len(r) >= 3 and r[0] == '2' and r[1] == '282']
    return rows[0][2]


def test_positive_map_equals_join_and_validates():
    t = _text()
    occ, _ = SM.trace(t)
    assert SM.emitted_words(occ) == D.join_split_maqsura(t.split())
    ok, why = SM.validate(t, occ)
    assert ok, why[:5]


def test_mutation_dropped_occurrence_fails():
    t = _text()
    occ, _ = SM.trace(t)
    bad = copy.deepcopy(occ); del bad[10]
    assert not SM.validate(t, bad)[0]


def test_mutation_swapped_occurrences_fail():
    t = _text()
    occ, _ = SM.trace(t)
    bad = copy.deepcopy(occ); bad[3], bad[4] = bad[4], bad[3]
    assert not SM.validate(t, bad)[0]


def test_mutation_duplicate_part_fails():
    t = _text()
    occ, _ = SM.trace(t)
    bad = copy.deepcopy(occ); bad.insert(5, copy.deepcopy(bad[5]))
    assert not SM.validate(t, bad)[0]


def test_mutation_hidden_change_fails():
    t = _text()
    occ, _ = SM.trace(t)
    bad = copy.deepcopy(occ)
    bad[7]['parts'][0]['emitted'] = bad[7]['parts'][0]['emitted'] + 'ا'   # تغيير خفي بعملية EXACT
    ok, why = SM.validate(t, bad)
    assert not ok and any(w.startswith('HIDDEN_CHANGE') for w in why), why[:3]


def test_mutation_undeclared_op_fails():
    t = _text()
    occ, _ = SM.trace(t)
    bad = copy.deepcopy(occ)
    bad[2]['parts'][0]['op'] = 'SILENT_EDIT'
    ok, why = SM.validate(t, bad)
    assert not ok and any('UNDECLARED_OP' in w for w in why), why[:3]


def test_declared_ops_are_counted_for_register():
    t = _text()
    occ, _ = SM.trace(t)
    ops = {}
    for o in occ:
        for p in o['parts']:
            ops[p['op']] = ops.get(p['op'], 0) + 1
        for p in o['dropped']:
            ops[p['op']] = ops.get(p['op'], 0) + 1
    assert set(ops) <= set(SM.OPS), ops
    assert ops == {'EXACT': 128, 'VOCATIVE_SPLIT': 1, 'MAQSURA_JOIN': 1, 'TANWIN_ALIF_DROPPED': 1}, ops


def test_vocative_rest_rewrite_is_traced_on_its_own():
    # 2:282 لا يحوي هذه الصورة؛ نختبرها بحالة مصطنعة: يَٰٓـَٔادَمُ
    sample = 'يَٰٓـَٔادَمُ'
    occ, _ = SM.trace(sample)
    ops = [p['op'] for o in occ for p in o['parts']]
    assert 'VOCATIVE_REST_REWRITE' in ops, ops
    rew = [p for o in occ for p in o['parts'] if p['op'] == 'VOCATIVE_REST_REWRITE'][0]
    assert rew['source'] != rew['emitted'] and SM.OPS['VOCATIVE_REST_REWRITE']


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
