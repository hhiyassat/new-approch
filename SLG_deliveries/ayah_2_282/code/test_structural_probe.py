# -*- coding: utf-8 -*-
"""اختبارات المسبار (الإصدار الرابع، تجريبي): التقطيع داخل الكلمة، وتمثيل المضيف، والهمزة غير المحسومة،
والمثال الموجب المتعدد الخلايا، والضابط المضاد، والتحقق بالإفساد."""
import sys, os, copy, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import structural_probe as P
from gate import build_cells, syllabify


def _saved(word):
    return json.loads(json.dumps(P.certificate(word)))


def _by(word, name):
    hs = [h for h in P.certificate(word)['hypotheses'] if h['hypothesis'] == name]
    assert hs, (word, name)
    return hs[0]


def test_standalone_host_not_required_and_no_host_syllable_gate():
    h = _by('نَكْتُبُهُ', 'PRONOUN_SUFFIX[هُ]')
    assert h['structural']['checks']['HOST_STANDALONE_SYLLABLES'][0] == 'NOT_REQUIRED'
    assert 'HOST_LEGAL_SYLLABLES' not in h['structural']['checks']
    assert h['structural']['checks']['HOST_REPRESENTATION'] == ('DONE', 'FOUND')


def test_multicell_positive_example_naktubuhuma():
    h = _by('نَكْتُبُهُمَا', 'PRONOUN_SUFFIX[هُمَا]')
    assert h['verdict'] == 'STRUCTURAL_OPEN'
    assert h['observed']['cut_text_index'] == 8
    assert h['structural']['suffix_cells'] == 2
    assert h['structural']['checks']['HOST_REPRESENTATION'] == ('DONE', 'FOUND')


def test_multicell_negative_control_identity_changed():
    # ه بفتحة بدل ضمة: هوية الخلية تغيّرت، فلا يتطابق هُمَا
    names = [h['hypothesis'] for h in P.certificate('نَكْتُبُهَمَا')['hypotheses']]
    assert 'PRONOUN_SUFFIX[هُمَا]' not in names
    assert _by('نَكْتُبُهَمَا', 'PRONOUN_SUFFIX[none]')['verdict'] == 'NOT_EVALUATED'   # المورد غير معلن التغطية


def test_prefix_and_suffix_on_same_stem_cells():
    full = _by('نَكْتُبُهُمَا', 'PRONOUN_SUFFIX[هُمَا]')['structural']['stem_slice_identities']
    bare = build_cells('نَكْتُبُ')
    assert full == [c.identity() for c in bare][1:]      # الجذع نفسه: ك ت ب
    assert _by('نَكْتُبُهُمَا', 'PRESENT_PREFIX')['verdict'] == 'STRUCTURAL_OPEN'


def test_alif_hamza_prefix_open_not_positive():
    h = _by('أُكْتُبُ', 'PRESENT_PREFIX')
    assert h['verdict'] == 'STRUCTURAL_OPEN'
    assert h['structural']['checks']['HAMZA_SEAT'][1] == 'RECORDED:أ:u'


def test_wasla_shape_not_decided_by_kasra_sukun_alone():
    # إِنْكَتَبَ: الهمزة غير محسومة، فلا تُرفض السابقة ولا تُقبل همزة وصل بالاستنتاج
    h = _by('إِنْكَتَبَ', 'PRESENT_PREFIX')
    assert h['verdict'] == 'STRUCTURAL_OPEN'
    assert h['structural']['checks']['HAMZA_SEAT'][1].startswith('UNRESOLVED:إ')
    assert 'WASLA' not in json.dumps(h['structural'])


def test_kasra_on_alif_hamza_representation_integrity():
    h = _by('أِكْتُبُ', 'PRESENT_PREFIX')
    letter = [c for c in h['observed']['components'] if c['kind'] == 'LETTER'][0]
    assert letter['char'] == 'أ'
    assert h['structural']['checks']['PREFIX_VOWEL_OBSERVED'][1] == 'RECORDED:i'
    assert h['verdict'] == 'STRUCTURAL_OPEN'


def test_bu_not_rejected_when_scope_is_not_declared_complete():
    # المورد لا يعلن تغطية الباب: بُ تبقى NOT_EVALUATED، لا مرفوضة ولا مثبتة
    h = _by('نَكْتُبُ', 'PRONOUN_SUFFIX[none]')
    assert h['verdict'] == 'NOT_EVALUATED'
    assert h['structural']['rejections'] == []
    assert h['structural']['checks']['PARADIGM_ENTRY'][0] == 'NOT_EVALUATED'

def test_waw_range_is_madd_and_silent_alif_cells_untouched():
    h = _by('كَفَرُوا', 'WAW_ALIF_SUFFIX')
    assert h['observed']['range_component_ids'] == ['MADD@6', 'SILENT_ALIF@7']
    assert h['verdict'] == 'STRUCTURAL_OPEN'
    assert h['structural']['checks']['JUNCTION_VOWEL_OBSERVED'][1] == 'UNASSIGNED:u'
    assert P.certificate('كَفَرُوا')['cells'] == [(c.idx, c.carrier, c.vowel, c.sukun, c.long) for c in build_cells('كَفَرُوا')]


def test_waw_rejected_when_written_waw_absent():
    assert _by('نَكْتُبُ', 'WAW_ALIF_SUFFIX')['verdict'] == 'STRUCTURAL_REJECTED'
    assert _by('رَيْبَ', 'WAW_ALIF_SUFFIX')['verdict'] == 'STRUCTURAL_REJECTED'


def test_rejection_scope_per_hypothesis():
    assert _by('كَفَرُوا', 'PRESENT_PREFIX')['verdict'] == 'STRUCTURAL_REJECTED'
    assert _by('كَفَرُوا', 'WAW_ALIF_SUFFIX')['verdict'] == 'STRUCTURAL_OPEN'


def test_no_licensed_and_rules_marked():
    for w in ('نَكْتُبُ', 'نَكْتُبُهُ', 'نَكْتُبُهُمَا', 'كَفَرُوا', 'رَيْبَ', 'أُكْتُبُ', 'أِكْتُبُ', 'إِنْكَتَبَ'):
        c = P.certificate(w)
        assert c['trial'] is True
        for h in c['hypotheses']:
            assert h['verdict'] in ('STRUCTURAL_REJECTED', 'STRUCTURAL_OPEN', 'NOT_EVALUATED')
            assert h['license']['status'] == 'NOT_AVAILABLE'


def test_observed_independent_of_resource_file():
    def obs(word):
        return {h['hypothesis']: h['observed'] for h in P.certificate(word)['hypotheses']
                if h['hypothesis'] in ('PRESENT_PREFIX', 'WAW_ALIF_SUFFIX')}
    before = obs('نَكْتُبُهُمَا')
    saved = P.PARADIGM
    try:
        P.PARADIGM = {**saved, 'entries': []}
        after = obs('نَكْتُبُهُمَا')
    finally:
        P.PARADIGM = saved
    assert before == after


def test_syllables_come_from_whole_word():
    for w in ('نَكْتُبُ', 'نَكْتُبُهُمَا'):
        sy, _ = syllabify(copy.deepcopy(build_cells(w)))
        assert P.certificate(w)['syllables'] == [(s['shape'], list(s['cells'])) for s in sy]


def test_verify_accepts_honest_certificate():
    for w in ('نَكْتُبُ', 'نَكْتُبُهُمَا', 'كَفَرُوا', 'إِنْكَتَبَ'):
        assert P.verify(_saved(w), w) == []


def test_verify_rejects_changed_source_kind_same_text():
    w = 'كَفَرُوا'
    cert = _saved(w)
    for c in cert['components']:
        if c['id'] == 'MADD@6':
            c['kind'] = 'EXTRA_LETTER'
    assert P.verify(cert, w) != []


def test_verify_rejects_dropped_component():
    w = 'كَفَرُوا'
    cert = _saved(w)
    cert['components'] = [c for c in cert['components'] if c['id'] != 'SILENT_ALIF@7']
    assert P.verify(cert, w) != []


def test_verify_rejects_duplicated_component():
    w = 'كَفَرُوا'
    cert = _saved(w)
    cert['components'] = cert['components'] + [dict(cert['components'][-1])]
    assert 'DUPLICATE_COMPONENT' in P.verify(cert, w)


def test_verify_rejects_changed_cell_identity():
    w = 'نَكْتُبُ'
    cert = _saved(w)
    idx, carrier, vowel, sukun, long_ = cert['cells'][2]
    cert['cells'][2] = (idx, carrier, 'a', sukun, long_)
    assert 'CELLS_MISMATCH' in P.verify(cert, w)


def _ha(word, form):
    h = [x for x in P.certificate(word)['hypotheses'] if x['hypothesis'] == 'PRONOUN_SUFFIX[' + form + ']']
    return h[0] if h else None


def test_ha_accept_naktubuhu_and_minhu_no_skip_over_sukun():
    h = _ha('نَكْتُبُهُ', 'هُ')
    assert h['structural']['checks']['HA_VOWEL_FIT'][1].startswith('FIT:ACCEPT:expected=u:got=u')
    m = _ha('مِنْهُ', 'هُ')
    assert m['structural']['checks']['HA_VOWEL_FIT'][1].startswith('FIT:ACCEPT:expected=u:got=u')
    # السابق المباشر هو النون الساكنة، لا كسرة الميم
    assert "'carrier': 'ن'" in m['structural']['checks']['HA_VOWEL_FIT'][1]
    assert m['verdict'] == 'STRUCTURAL_OPEN'


def test_ha_rule_would_fail_if_it_skipped_sukun_to_kasra():
    # الضابط المضاد: الحركة السابقة للنون الساكنة في مِنْهُ كسرة (الميم)، فلو تجاوزت النون إليها لطلبت «هِ».
    from gate import build_cells
    cells = build_cells('مِنْهُ')
    ha_idx = len(cells) - 1
    assert cells[ha_idx - 2].vowel == 'i'          # الكسرة البعيدة موجودة
    state, expected, got, ctx = P.ha_vowel_rule(cells, ha_idx)
    assert expected == 'u' and state == 'ACCEPT'   # والقاعدة لا تتجاوز الساكن إليها


def test_ha_conflict_recorded_not_rejected():
    h = _ha('عَلَيْهُ', 'هُ')
    assert h['structural']['checks']['HA_VOWEL_FIT'][1].startswith('FIT:CONFLICT:expected=i:got=u')
    assert any('تعارض' in c for c in h['structural']['conflicts'])
    assert h['verdict'] == 'STRUCTURAL_OPEN'        # لا يُحكم بخطأ النص


def test_ha_kasra_context_expects_kasra_and_records_context():
    h = _ha('عَلَيْهِ', 'هِ')
    assert h['structural']['checks']['HA_VOWEL_FIT'][1].startswith('FIT:ACCEPT:expected=i:got=i')
    assert "'carrier': 'ي'" in h['structural']['checks']['HA_VOWEL_FIT'][1]


def test_ha_conflict_on_kasra_before_damma_ha_is_recorded_only():
    h = _ha('نَكْتُبِهُ', 'هُ')
    assert h['structural']['checks']['HA_VOWEL_FIT'][1].startswith('FIT:CONFLICT:expected=i:got=u')
    assert h['verdict'] == 'STRUCTURAL_OPEN'


def test_ha_scope_excludes_plural_and_fatha():
    p = _ha('نَكْتُبُهُمَا', 'هُمَا')
    assert p['structural']['checks']['HA_VOWEL_FIT'][0] == 'NOT_EVALUATED'
    assert 'هُمَا' not in P.HA_SINGULAR_FORMS and 'هِمَا' not in P.HA_SINGULAR_FORMS
    f = _ha('نَكْتُبَهَا', 'هَا')
    assert f['structural']['checks']['HA_VOWEL_FIT'][0] == 'NOT_EVALUATED'


def test_fit_is_partial_and_morph_compat_remains_not_implemented():
    h = _ha('نَكْتُبُهُ', 'هُ')
    assert h['structural']['checks']['HA_VOWEL_FIT_SCOPE_NOTE'][1].startswith('فحص جزئي')
    assert h['structural']['checks']['HOST_MORPH_COMPAT'][0] == 'NOT_IMPLEMENTED'


def test_non_ha_suffix_keeps_morph_compat_not_implemented():
    h = _ha('نَكْتُبُكَ', 'كَ')
    assert h is not None
    assert h['structural']['checks']['HOST_MORPH_COMPAT'][0] == 'NOT_IMPLEMENTED'
    assert 'HA_VOWEL_FIT' not in h['structural']['checks'] or h['structural']['checks']['HA_VOWEL_FIT'][0] in ('NOT_APPLICABLE', 'NOT_EVALUATED')


def test_suffix_range_includes_madd_alif_for_ha_and_humaa():
    ha = _ha('نَكْتُبُهَا', 'هَا')
    assert 'MADD@10' in ha['observed']['range_component_ids']
    hm = _ha('نَكْتُبُهُمَا', 'هُمَا')
    assert any(i.startswith('MADD@') for i in hm['observed']['range_component_ids'])


def test_shadda_components_unique_and_derived_from_one_source():
    comps = P.certificate('نَكْتُبُهُنَّ')['components']
    ids = [c['id'] for c in comps]
    assert len(ids) == len(set(ids))
    derived = [c for c in comps if c['kind'] == 'DERIVED_LETTER']
    assert len(derived) == 1 and derived[0]['parent'] == 'LETTER@10'


def test_shadda_certificate_passes_verify_and_cut_inside_rejected():
    w = 'نَكْتُبُهُنَّ'
    assert P.verify(_saved(w), w) == []
    assert _ha(w, 'هُنَّ')['verdict'] == 'STRUCTURAL_OPEN'
    cand = _by(w, 'PRONOUN_SUFFIX[نَ]')
    assert cand['verdict'] == 'STRUCTURAL_REJECTED'
    assert any(r.startswith('CUT_INSIDE_SHADDA') for r in cand['structural']['rejections'])


def test_waw_with_trailing_sukun_on_alif_keeps_mark_and_source():
    h = _by('كَفَرُواْ', 'WAW_ALIF_SUFFIX')
    assert h['verdict'] == 'STRUCTURAL_OPEN'
    assert 'NO_EFFECT_ASSIGNED' in h['structural']['checks']['FINAL_MARK_ON_SILENT_ALIF'][1]
    assert 'MARK@' in ' '.join(h['observed']['range_component_ids'])


def test_verify_detects_word_field_change():
    w = 'نَكْتُبُ'
    cert = _saved(w)
    cert['word'] = 'نَكْتُبُهُ'
    assert 'WORD_MISMATCH' in P.verify(cert, w)


def test_verify_detects_rules_change_even_when_recomputed():
    w = 'نَكْتُبُهُ'
    cert = _saved(w)
    cert['rules']['HA_VOWEL_HARMONY']['status'] = 'VERIFIED'
    assert 'RULES_MISMATCH' in P.verify(cert, w)


def test_verify_detects_rules_hash_change():
    w = 'نَكْتُبُهُ'
    cert = _saved(w)
    cert['rules_sha256'] = '0' * 64
    assert 'RULES_HASH_MISMATCH' in P.verify(cert, w)


def test_verify_detects_resource_change():
    w = 'نَكْتُبُهُ'
    cert = _saved(w)
    cert['resource_sha256'] = '1' * 64
    assert 'RESOURCE_HASH_MISMATCH' in P.verify(cert, w)
    cert2 = _saved(w)
    cert2['resource_file'] = 'data/other.json'
    assert 'RESOURCE_FILE_MISMATCH' in P.verify(cert2, w)


def test_verify_rejects_unknown_key_and_dropped_component_even_if_text_same():
    w = 'كَفَرُوا'
    cert = _saved(w)
    cert['extra'] = 1
    assert 'UNKNOWN_KEY:extra' in P.verify(cert, w)
    cert2 = _saved(w)
    cert2['components'] = [c for c in cert2['components'] if c['id'] != 'SILENT_ALIF@7']
    assert P.verify(cert2, w) != []


def test_tanwin_host_rejects_pronoun_accept_control_passes():
    # كِتَابُهُ: لا دليل اسمية معلن على المضيف، فالقاعدة NOT_EVALUATED: لا رفض ولا إثبات انطباق
    ok = _ha('كِتَابُهُ', 'هُ')
    assert ok['structural']['checks']['NO_TANWIN_BEFORE_PRONOUN'] == ('NOT_EVALUATED', 'NO_DECLARED_NOUN_CLASS_EVIDENCE')
    assert 'NO_TANWIN_BEFORE_PRONOUN' not in ok['structural']['rules']
    assert ok['verdict'] == 'STRUCTURAL_OPEN'
    # كِتَابٌهُ: التنوين دليل اسمية معلن، فالقاعدة تنطبق وترفض
    bad = _ha('كِتَابٌهُ', 'هُ')
    assert bad['structural']['checks']['NO_TANWIN_BEFORE_PRONOUN'][1] == 'NOUN_CLASS_EVIDENCE:TANWIN'
    assert bad['verdict'] == 'STRUCTURAL_REJECTED'
    assert 'NO_TANWIN_BEFORE_PRONOUN' in bad['structural']['rules']

def test_verb_host_tanwin_rule_applicability_is_checked_not_only_verdict():
    # نَكْتُبُهُ: الفحص يسجّل أن القاعدة لم تنطبق لغياب الدليل، لا أنها غير موجودة
    h = _ha('نَكْتُبُهُ', 'هُ')
    trace = {t['rule']: t['status'] for t in h['structural']['rule_trace']}
    assert trace['NO_TANWIN_BEFORE_PRONOUN'] == 'NOT_EVALUATED'
    assert 'NO_TANWIN_BEFORE_PRONOUN' in P.RULES
    assert 'NO_TANWIN_BEFORE_PRONOUN' not in h['structural']['rules']
    assert h['verdict'] == 'STRUCTURAL_OPEN'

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
