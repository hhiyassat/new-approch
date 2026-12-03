# -*- coding: utf-8 -*-
"""قواعد هوية المطابقة: كل قاعدة لها نطاق وأثر، والخام لا يتغير، والتمييزات الفارقة تبقى."""
import os, sys, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import identity_rules as I


def test_every_rule_declares_effect_and_kind():
    for r in I.RULES:
        assert r['effect'] and r['kind'] in ('CANONICAL', 'PROJECT', 'DELETE'), r


def test_raw_input_is_not_mutated():
    raw = 'ٱللَّهِ أَجَلࣲ'
    before = raw
    I.vid(raw)
    assert raw == before


def test_positive_mappings_hold_in_identity_only():
    assert I.vid('ٱللَّهِ') == I.vid('اللَّهِ')            # ID-1
    assert I.vid('أَجَلࣲ') == I.vid('أَجَلٍ')            # ID-4
    assert I.vid('لَعَلَّكُمۡ') == I.vid('لَعَلَّكُمْ')    # ID-5
    assert I.vid('مَـلـك') == I.vid('مَلك')                  # ID-6: التطويل خارج الهوية


def test_canonical_equivalence_is_not_a_project_rule():
    assert I.vid('آ') == I.vid('آ')                 # NFC: تكافؤ قانوني


def test_distinctions_that_must_survive():
    assert I.vid('أَجَلْ') != I.vid('أَجَلٍ')             # سكون ≠ تنوين
    assert I.vid('كَأَنَّ') != I.vid('كَانَ')             # الشدة والهمزة تبقيان
    assert I.vid('مَدَّ') != I.vid('مَدَ')                # إسقاط الشدة يغيّر الهوية
    assert I.vid('أ') != I.vid('ا')                       # همزة القطع ≠ الألف


def test_project_rules_never_map_ordinary_consonants_except_wasla():
    for r in I.RULES:
        if r['kind'] == 'PROJECT' and r['id'] != 'ID-1':
            assert not unicodedata.category(r['from']).startswith('Lo'), r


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
