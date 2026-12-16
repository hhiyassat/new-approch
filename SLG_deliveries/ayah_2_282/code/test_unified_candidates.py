# -*- coding: utf-8 -*-
"""اختبارات المسار الموحَّد v3: عرض المصدر، وفصل الأهلية عن الوظيفة، والأخطاء المصححة، والتجريبية."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unified_candidates as U

WORDS = ('بِسْمِ', 'نَكْتُبُ', 'نَكْتُبُهُ', 'نَكْتُبُهُمَا', 'نَكْتُبُهُنَّ', 'كَفَرُواْ', 'رَيْبَ', 'ذَٰلِكَ', 'وَٱلنَّاسِ', 'نَارٌ', 'نَكْتُبُكَ')
VERDICTS = {'OPEN', 'REJECTED', 'NOT_PROPOSED', 'NO_AFFIX_PROPOSAL'}


def _c(word, cid):
    return [x for x in U.unified_candidates(word) if x['id'] == cid][0]


def test_partition_kept_and_source_reconstructs_word_exactly():
    for w in WORDS:
        full = U._source(__import__('structural_probe').components(w))
        for c in U.unified_candidates(w):
            assert c['partition_ok'], (w, c['id'])
            assert c['prefix'] + c['remainder'] + c['suffix'] == full, (w, c['id'])


def test_shadda_word_displays_source_once_not_doubled():
    # نَكْتُبُهُنَّ: العرض الأصلي لا يكرر النون ولا الشدة
    assert 'ننّ' not in U._source(__import__('structural_probe').components('نَكْتُبُهُنَّ'))
    assert U.unified_candidates('نَكْتُبُهُنَّ')[0]['prefix'] + U.unified_candidates('نَكْتُبُهُنَّ')[0]['remainder'] + U.unified_candidates('نَكْتُبُهُنَّ')[0]['suffix'] == 'نَكْتُبُهُنَّ'


def test_rayb_no_prefix_opened_for_missing_table():
    # رَيْبَ: الراء خارج الجدول، فلا تُفتح كسابقة، ولا تُرفض بسبب القائمة
    c = _c('رَيْبَ', 'P1S0')
    assert c['verdict'] == 'NOT_PROPOSED'
    assert c['reasons'][0].startswith('NOT_IN_ELIGIBILITY_TABLE')
    assert all(x['verdict'] != 'OPEN' for x in U.unified_candidates('رَيْبَ') if x['prefix'])


def test_error1_madd_prefix_is_not_proposed_and_madd_kept():
    c = _c('نَارٌ', 'P1S0')
    assert c['prefix'] == 'نَا'
    assert c['verdict'] == 'NOT_PROPOSED'
    assert c['reasons'][0].startswith('PREFIX_WITH_MADD_NOT_IN_TABLE')


def test_error2_nak_composite_not_proposed_without_composition_rule():
    c = _c('نَكْتُبُهُ', 'P2S0')
    assert c['verdict'] == 'NOT_PROPOSED'
    assert c['reasons'][0].startswith('COMPOSITION_RULE_NOT_IMPLEMENTED')
    assert not any('UNVOWELLED' in r for x in U.unified_candidates('نَكْتُبُهُ') for r in x['reasons'])


def test_error3_kaf_identity_checked_against_resource_and_opened():
    c = _c('نَكْتُبُكَ', 'P0S1')
    assert c['suffix'] == 'كَ' and c['verdict'] == 'OPEN'


def test_remainder_starting_with_sukun_is_not_rejected():
    c = _c('نَكْتُبُ', 'P1S0')
    assert c['remainder'].startswith('كْ') and c['verdict'] == 'OPEN'
    assert c['checks']['REMAINDER_PRONOUNCEABLE_ALONE'] == 'NOT_JUDGED'


def test_composition_never_open():
    for w in WORDS:
        for c in U.unified_candidates(w):
            letters = [i for i in c['prefix_ids'] if i.startswith(('LETTER', 'DERIVED'))]
            if len(letters) > 1:
                assert c['verdict'] != 'OPEN', (w, c['id'])


def test_waw_range_kept_with_scope_evidence_pending():
    c = _c('كَفَرُواْ', 'WAW')
    assert c['verdict'] == 'OPEN'
    assert any(p.startswith('MADD_REMOVAL_NEEDS_SCOPE_EVIDENCE') for p in c['pending'])


def test_shadda_cut_is_a_hard_reject_only_for_that_hypothesis():
    c = _c('نَكْتُبُهُنَّ', 'P1S1')
    assert c['verdict'] == 'REJECTED' and c['reasons'][0].startswith('CUT_INSIDE_SHADDA')
    assert _c('نَكْتُبُهُنَّ', 'P1S3')['verdict'] == 'OPEN'


def test_no_affix_candidate_and_only_known_verdicts():
    for w in WORDS:
        assert _c(w, 'P0S0')['verdict'] == 'NO_AFFIX_PROPOSAL'
        for c in U.unified_candidates(w):
            assert c['verdict'] in VERDICTS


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
    sys.exit(1 if fails else 0)
