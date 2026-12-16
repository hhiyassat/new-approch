# -*- coding: utf-8 -*-
"""اختبارات أمر التشغيل الواحد: عدّ الحالات، والنص غير المشكول، والرمز غير المدعوم، والاتساق،
وإعادة التحقق من certificates.jsonl، والإفساد."""
import sys, os, json, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_structural as R
import structural_probe as P

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tests_fixtures', 'sura2_sample.tsv')


def _run():
    out = tempfile.mkdtemp(prefix='runstruct_')
    summary = R.run(FIX, 2, out)
    return out, summary


def test_run_counts_unvocalized_and_unsupported_without_judgement():
    out, s = _run()
    expected = sum(len(R.join_split_maqsura(line.rstrip('\n').split('\t')[2].split()))
                   for line in open(FIX, encoding='utf-8') if line.strip())
    assert s['words'] == expected                    # عدّ مستقل من الملف نفسه
    assert s['unvocalized'] == 1          # الم
    # تغيير التصنيف: مِاْئَةَ رموزها مدعومة، والخطأ خطأ محرك (ألف بلا حامل) لا رمز غير مدعوم
    assert s.get('unsupported', 0) == 0
    assert s['engine_error'] == 1
    assert s['inconsistent'] == 0
    assert s['licensed'] == 0


def test_occurrence_table_has_every_word_and_hypothesis_rows():
    out, s = _run()
    occ = open(os.path.join(out, 'structural_occurrences.tsv'), encoding='utf-8').read().splitlines()
    assert len(occ) - 1 == s['words']
    hyp = open(os.path.join(out, 'structural_hypotheses.tsv'), encoding='utf-8').read().splitlines()
    assert 'occurrence_id' in hyp[0] and 'verdict' in hyp[0]
    assert all(line.count('\t') == hyp[0].count('\t') for line in hyp)   # كل صف بالأعمدة نفسها


def test_no_licensed_verdict_in_outputs():
    out, _ = _run()
    text = open(os.path.join(out, 'structural_hypotheses.tsv'), encoding='utf-8').read()
    assert 'LICENSED' not in text


def test_reverify_jsonl_passes_then_detects_tamper():
    out, _ = _run()
    words = {}
    for line in open(FIX, encoding='utf-8'):
        s, ay, text = line.rstrip('\n').split('\t')
        for i, w in enumerate(R.join_split_maqsura(text.split()), 1):
            words[f'{s}:{ay}:{i}'] = w
    n, bad = R.verify_jsonl(os.path.join(out, 'certificates.jsonl'), words)
    assert n > 0 and bad == []
    # إفساد: تغيير الكلمة المسجّلة في سجل واحد يجب أن يُكشف
    tampered = os.path.join(out, 'tampered.jsonl')
    lines = open(os.path.join(out, 'certificates.jsonl'), encoding='utf-8').read().splitlines()
    rec = json.loads(lines[0])
    rec['certificate']['word'] = rec['certificate']['word'] + 'ً'
    lines[0] = json.dumps(rec, ensure_ascii=False)
    open(tampered, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    _, bad2 = R.verify_jsonl(tampered, words)
    assert rec['occurrence_id'] in bad2


def test_consistency_detects_verdict_without_reason():
    cert = P.certificate('كِتَابٌهُ')
    for h in cert['hypotheses']:
        if h['verdict'] == 'STRUCTURAL_REJECTED':
            h['structural']['rejections'] = []
            break
    assert any(e.startswith('REJECTED_WITHOUT_REASON') for e in R.consistency_errors(cert, 'كِتَابٌهُ'))


def test_pair_layer_keeps_open_with_deferral_and_rejects_when_a_side_rejects():
    import run_structural as RS
    cert = P.certificate('نَكْتُبُهُمَا')
    rows = RS.pair_rows('2', '1', 1, 'نَكْتُبُهُمَا', cert)
    assert len(rows) == 1 and rows[0]['pair_verdict'] == 'STRUCTURAL_OPEN'
    assert 'VERB_FORM_IDENTITY' in rows[0]['deferred'] and 'VERB_HOST_RULE_TABLE' in rows[0]['deferred']
    assert rows[0]['stem_identities'].startswith('ك')
    rej = RS.pair_rows('2', '1', 1, 'كَتَبْتُ', P.certificate('كَتَبْتُ'))
    assert rej and all(r['pair_verdict'] == 'STRUCTURAL_REJECTED' and r['deferred'] == '' for r in rej)


def test_pairs_never_license():
    import run_structural as RS
    for w in ('نَكْتُبُهُمَا', 'كَتَبْتُ', 'مِنْهُ'):
        for r in RS.pair_rows('2', '1', 1, w, P.certificate(w)):
            assert r['license'] == 'NOT_AVAILABLE' and r['pair_verdict'] != 'LICENSED'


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
