# -*- coding: utf-8 -*-
"""أمر التشغيل الواحد للمسار البنيوي (SLG): يقرأ ملف القرآن (TSV: سورة\\tآية\\tنص)،
ويحسب لكل وقوع فرضياته (السابقة، واللواحق المتصلة، وواو الجماعة) بالخلايا وهوياتها،
ثم يتحقق من اتساق كل شهادة، ويكتب جدولًا لكل وقوع وجدولًا لكل فرضية.

الاستخدام:
    python3 run_structural.py --tsv path/to/quran_hafs.tsv --sura 2 --out out_dir
    python3 run_structural.py --tsv path/to/quran_hafs.tsv --sura 2 --out out_dir --verify-jsonl out_dir/certificates.jsonl

الحدود: لا حكم مرخّص في هذا المسار. الحكم بنيوي فقط: STRUCTURAL_REJECTED أو STRUCTURAL_OPEN أو NOT_EVALUATED.
الجذر لا يُسمّى هنا، والمتبقي يُعرض بخلاياه وحركاته فقط.
النص غير المشكول لا يُحكم عليه (UNVOCALIZED_INPUT).
"""
import argparse, json, os, sys, time, csv

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import structural_probe as P                       # المحرك: نفس وحدة المسبار، بلا نسخة ثانية
from gate import MARKCHARS
from dagger_normalize import join_split_maqsura

VERDICTS = {'STRUCTURAL_REJECTED', 'STRUCTURAL_OPEN', 'NOT_EVALUATED'}
PENDING_STATES = {'NEEDS_LEXICON', 'NEEDS_SOURCE'}


def consistency_errors(cert, word):
    """اتساق الشهادة: إعادة التحقق، والتوافق بين الحكم والرفض والقواعد، وتفرد المكوّنات."""
    errs = list(P.verify(json.loads(json.dumps(cert)), word))
    for h in cert['hypotheses']:
        st = h['structural']
        name = h['hypothesis']
        if h['verdict'] not in VERDICTS:
            errs.append(f'BAD_VERDICT:{name}')
        if h['verdict'] == 'STRUCTURAL_REJECTED' and not st['rejections']:
            errs.append(f'REJECTED_WITHOUT_REASON:{name}')
        if h['verdict'] != 'STRUCTURAL_REJECTED' and st['rejections']:
            errs.append(f'REASON_WITHOUT_REJECTION:{name}')
        if h['verdict'] == 'NOT_EVALUATED' and st['rejections']:
            errs.append(f'NOT_EVALUATED_WITH_REJECTION:{name}')
        for r in st['rejections']:
            rid = r.split(':')[0]
            if rid not in st['rules'] or rid not in P.RULES:
                errs.append(f'REJECTION_RULE_MISSING:{name}:{rid}')
        errs.extend(f'{name}:{e}' for e in st.get('rule_trace_errors', []))
    return errs


VERB_HOST_DEFERRAL = [
    'VERB_FORM_IDENTITY: NEEDS_LEXICON (تحديد صيغة الفعل الصرفية يحتاج معجمًا؛ لا جدول صيغ في المستودع)',
    'VERB_HOST_RULE_TABLE: NEEDS_SOURCE (قواعد اتصال اللاحقة بالفعل حسب الصيغة لم تُوثَّق بنص أولي)',
]


def pair_rows(sura, ayah, idx, word, cert):
    """فحص السابقة والجذع واللاحقة معًا على الخلايا نفسها، دون تقطيع الجذع وحده ودون تسمية جذر.
    الحكم المجمّع: مرفوض إذا رُفض أحد أطرافه، وإلا مفتوح مع تأجيل صيغة الفعل وجدول القواعد بسببهما."""
    occ = f'{sura}:{ayah}:{idx}'
    hyps = cert['hypotheses']
    pre = [h for h in hyps if h['hypothesis'] == 'PRESENT_PREFIX']
    suf = [h for h in hyps if h['hypothesis'].startswith('PRONOUN_SUFFIX[') and 'none' not in h['hypothesis']]
    rows = []
    for p in pre:
        for s in suf:
            stem = s['structural'].get('stem_slice_identities')
            if stem is None:
                continue
            rejected = p['verdict'] == 'STRUCTURAL_REJECTED' or s['verdict'] == 'STRUCTURAL_REJECTED'
            reasons = (p['structural']['rejections'] + s['structural']['rejections']) if rejected else []
            rows.append({
                'occurrence_id': occ, 'raw': word,
                'prefix_verdict': p['verdict'], 'suffix': s['hypothesis'], 'suffix_verdict': s['verdict'],
                'stem_identities': ' '.join(f'{c[0]}{c[1] or ""}{"ْ" if c[2] else ""}' for c in stem),
                'pair_verdict': 'STRUCTURAL_REJECTED' if rejected else 'STRUCTURAL_OPEN',
                'pair_reasons': ' | '.join(reasons),
                'deferred': ' | '.join(VERB_HOST_DEFERRAL) if not rejected else '',
                'license': 'NOT_AVAILABLE',
            })
    return rows


def word_rows(sura, ayah, idx, word, cert, errs):
    occ = f'{sura}:{ayah}:{idx}'
    rows = []
    for h in cert['hypotheses']:
        st = h['structural']
        ch = st['checks']
        evidence = [k for k, (s, r) in ch.items() if s == 'DONE' and r and not str(r).startswith(('NOT_', 'MISSING', 'FAILED'))]
        pending = [f'{k}={r}' for k, (s, r) in ch.items() if s in PENDING_STATES or s == 'NOT_EVALUATED']
        notimpl = [k for k, (s, r) in ch.items() if s == 'NOT_IMPLEMENTED']
        rows.append({
            'occurrence_id': occ, 'sura': sura, 'ayah': ayah, 'word_index': idx, 'raw': word,
            'hypothesis': h['hypothesis'], 'verdict': h['verdict'],
            'cut_text_index': h['observed']['cut_text_index'], 'cut_vs_syllables': h['observed']['cut_vs_syllables'],
            'cells': ' '.join(f'{c[1]}{c[2] or ""}{"ْ" if c[3] else ""}{"*" if c[4] else ""}' for c in h['observed']['cells']),
            'range_components': ','.join(h['observed']['range_component_ids']),
            'rules_affecting': ','.join(st['rules']),
            'rejections': ' | '.join(st['rejections']),
            'evidence': ','.join(evidence),
            'deferred_with_reason': ' | '.join(pending),
            'not_implemented': ','.join(notimpl),
            'license': 'NOT_AVAILABLE',
            'consistency': 'OK' if not errs else 'ERRORS:' + ';'.join(errs[:3]),
        })
    return rows


def run(tsv, sura_filter, out_dir, jsonl_path=None):
    os.makedirs(out_dir, exist_ok=True)
    rows_word, rows_hyp, rows_pair, certs = [], [], [], []
    raw_tokens = after_join = 0
    counts = {'words': 0, 'unvocalized': 0, 'unsupported': 0, 'verdicts': {}, 'inconsistent': 0}
    t0 = time.time()
    with open(tsv, encoding='utf-8') as f:
        verses = [line.rstrip('\n').split('\t') for line in f if line.strip()]
    for sura, ayah, text in verses:
        if sura_filter and sura != str(sura_filter):
            continue
        raw_tokens += len(text.split())
        words = join_split_maqsura(text.split())
        after_join += len(words)
        for i, word in enumerate(words, 1):
            counts['words'] += 1
            occ = f'{sura}:{ayah}:{i}'
            if not any(ch in MARKCHARS for ch in word):
                counts['unvocalized'] += 1
                rows_word.append({'occurrence_id': occ, 'raw': word, 'status': 'UNVOCALIZED_INPUT',
                                  'consistency': 'NOT_JUDGED'})
                continue
            try:
                cert = P.certificate(word)
            except ValueError as exc:                      # رمز غير مدعوم: لا تخمين، ولا حكم
                # التمييز: رمز غير مدعوم فعلًا، أم خطأ من المحرك على رموز مدعومة (لا يُسمّى رمزًا)
                glyph = 'رمز غير مدعوم' in str(exc)
                key = 'unsupported' if glyph else 'engine_error'
                counts[key] = counts.get(key, 0) + 1
                rows_word.append({'occurrence_id': occ, 'raw': word,
                                  'status': 'UNSUPPORTED_GLYPH' if glyph else 'ENGINE_ERROR',
                                  'consistency': 'NOT_JUDGED', 'reason': str(exc)[:160]})
                continue
            errs = consistency_errors(cert, word)
            if errs:
                counts['inconsistent'] += 1
            for h in cert['hypotheses']:
                counts['verdicts'][h['verdict']] = counts['verdicts'].get(h['verdict'], 0) + 1
            rows_hyp.extend(word_rows(sura, ayah, i, word, cert, errs))
            rows_pair.extend(pair_rows(sura, ayah, i, word, cert))
            rows_word.append({'occurrence_id': occ, 'raw': word, 'status': 'ANALYSED',
                              'consistency': 'OK' if not errs else 'ERRORS',
                              'hypotheses': len(cert['hypotheses']),
                              'rejected': sum(h['verdict'] == 'STRUCTURAL_REJECTED' for h in cert['hypotheses']),
                              'open': sum(h['verdict'] == 'STRUCTURAL_OPEN' for h in cert['hypotheses']),
                              'not_evaluated': sum(h['verdict'] == 'NOT_EVALUATED' for h in cert['hypotheses'])})
            certs.append({'occurrence_id': occ, 'certificate': cert, 'consistency_errors': errs})
    def _write(name, rows):
        if not rows:
            return
        keys = []
        for r in rows:
            for k in r:
                if k not in keys:
                    keys.append(k)
        with open(os.path.join(out_dir, name), 'w', encoding='utf-8', newline='') as f:
            w = csv.DictWriter(f, fieldnames=keys, delimiter='\t')
            w.writeheader(); w.writerows(rows)
    for r in rows_word:
        r.setdefault('reason', '')   # عمود السبب ثابت في المخرج، حتى حين لا يوجد صف معلّل
    _write('structural_occurrences.tsv', rows_word)
    _write('structural_hypotheses.tsv', rows_hyp)
    _write('structural_pairs.tsv', rows_pair)
    with open(os.path.join(out_dir, 'certificates.jsonl'), 'w', encoding='utf-8') as f:
        for c in certs:
            f.write(json.dumps(c, ensure_ascii=False) + '\n')
    summary = dict(counts, pairs=len(rows_pair), seconds=round(time.time() - t0, 2), sura=sura_filter, source=os.path.basename(tsv),
                   source_sha256=__import__('hashlib').sha256(open(tsv, 'rb').read()).hexdigest(),
                   raw_split_tokens=raw_tokens, tokens_after_join=after_join,
                   rules_version=P.RULES_VERSION, rules_sha256=P._sha(P.RULES),
                   resource_sha256=P.PARADIGM['sha256'], licensed=0)
    with open(os.path.join(out_dir, 'summary.json'), 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    return summary


def verify_jsonl(path, tsv_words_by_occ):
    bad = []
    n = 0
    for line in open(path, encoding='utf-8'):
        rec = json.loads(line)
        word = tsv_words_by_occ.get(rec['occurrence_id'])
        n += 1
        if word is None or P.verify(rec['certificate'], word) or consistency_errors(rec['certificate'], word):
            bad.append(rec['occurrence_id'])
    return n, bad


def main(argv=None):
    ap = argparse.ArgumentParser(description='المسار البنيوي SLG: أمر تشغيل واحد')
    ap.add_argument('--tsv', required=True, help='ملف القرآن TSV: سورة\\tآية\\tنص')
    ap.add_argument('--sura', type=int, default=2, help='رقم السورة (البقرة = 2)')
    ap.add_argument('--out', default='out_structural', help='مجلد النتائج')
    ap.add_argument('--verify-jsonl', default=None, help='إعادة التحقق من certificates.jsonl لمخرجات سابقة')
    a = ap.parse_args(argv)
    if a.verify_jsonl:
        words = {}
        with open(a.tsv, encoding='utf-8') as f:
            for line in f:
                if not line.strip():
                    continue
                s, ay, text = line.rstrip('\n').split('\t')
                if s != str(a.sura):
                    continue
                for i, w in enumerate(join_split_maqsura(text.split()), 1):
                    words[f'{s}:{ay}:{i}'] = w
        n, bad = verify_jsonl(a.verify_jsonl, words)
        print(f'verified={n} failed={len(bad)}')
        return 1 if bad else 0
    summary = run(a.tsv, a.sura, a.out)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 1 if summary['inconsistent'] else 0


if __name__ == '__main__':
    sys.exit(main())
