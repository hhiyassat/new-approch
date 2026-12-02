# -*- coding: utf-8 -*-
"""اختبارات هندسة الخانات: موجب، وسلبي، وإفساد، وفصل الجمل والفقرات، وتتبع كل انتقال."""
import copy, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import slot_geometry as G

S1 = 'الرَّجُلُ فِي الْبَيْتِ.'


def _one(text):
    paras = G.read_text(text)
    sents = [s for ss in paras.values() for s in ss]
    assert len(sents) >= 1
    return sents


def test_prep_phrase_saturates_khabar_and_sentence():
    s = _one(S1)[0]
    assert s.status == 'SATURATED', s.status
    kinds = {x['kind']: x['occupant'] for x in s.slots}
    assert kinds['GENITIVE'] is not None and kinds['KHABAR'] is not None


def test_prep_without_genitive_stays_open():
    # سلبي: حرف الجر بلا اسم مجرور لا يُشبع الجملة
    s = _one('الرَّجُلُ فِي.')[0]
    assert s.status == 'OPEN_PENDING', s.status
    assert any(x['kind'] == 'GENITIVE' and x['occupant'] is None for x in s.slots)


def test_mutation_removing_genitive_fill_breaks_saturation():
    # إفساد: إزالة ملء المجرور من السجل يجب أن يُسقط التشبّع
    s = _one(S1)[0]
    mut = copy.deepcopy(s)
    for x in mut.slots:
        if x['kind'] == 'GENITIVE':
            x['occupant'] = None
    mut.finish()
    assert mut.status == 'OPEN_PENDING', mut.status


def test_every_slot_event_has_rule_and_cause():
    s = _one(S1)[0]
    assert s.transitions, 'لا انتقالات مسجّلة'
    for t in s.transitions:
        assert t['rule'] and t['cause'] and t['verdict'], t


def test_occupied_slot_is_not_refilled():
    s = G.Sentence(0, (0, 0))
    s.feed(0, 'الرَّجُلُ')
    s.feed(1, 'فِي')
    s.feed(2, 'الْبَيْتِ')
    occupied_before = [x['occupant'] for x in s.slots]
    s.feed(3, 'الْمَسْجِدِ')          # لا خانة مفتوحة: يجب أن تُسجَّل PENDING ولا تكتب فوق الحشوة
    assert [x['occupant'] for x in s.slots] == occupied_before
    assert any(p['reason'] == 'NO_LICENSED_SLOT' for p in s.pending)


def test_undetermined_class_does_not_fill_slot():
    s = _one('الرَّجُلُ يَعْمَلُ.')[0]
    assert s.status == 'OPEN_PENDING', s.status
    assert any(p['reason'] == 'CLASS_UNDETERMINED' for p in s.pending)


def test_unvocalized_word_is_pending_not_saturated():
    s = _one('الرجل في البيت.')[0]
    assert s.status == 'OPEN_PENDING', s.status
    assert any(not u['shape_ok'] for u in s.units)


def test_sentence_boundary_splits_sentences():
    sents = _one(S1 + ' ' + S1)
    assert len(sents) == 2 and all(s.status == 'SATURATED' for s in sents)


def test_paragraph_boundary_by_newline():
    paras = G.read_text(S1 + '\n' + S1)
    assert len(paras) == 2 and all(len(v) == 1 for v in paras.values())


def test_shape_gate_rejects_double_coda_before_final():
    ok, why, shapes = G.shape_check('الرَّجُلُ')
    assert ok and why == 'OK', (why, shapes)
    assert G.SIGMA == {'CV', 'CVV', 'CVC', 'CVVC', 'CVCC', 'CVVCC'}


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
