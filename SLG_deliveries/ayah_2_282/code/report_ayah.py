# -*- coding: utf-8 -*-
"""تقرير آية واحدة من المسار الحالي دون تعديل المحرّكات: مصفوفة لكل وقوع، وCSV، وHTML، وملخص.

الاستعمال: python3 report_ayah.py <quran_hafs.tsv> <sura> <ayah> <out_dir>
لا يضيف قواعد. يعرض الأخطاء والحدود كما هي.
"""
import copy, csv, html, json, os, sys, unicodedata, hashlib, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from gate import build_cells, syllabify, MARKCHARS
from dagger_normalize import join_split_maqsura
import structural_probe as P
import unified_candidates as U
import mabniyat_bind as MB


def cells_info(word):
    try:
        cells = build_cells(word)
    except ValueError as exc:
        return None, str(exc)
    out = []
    for c in cells:
        marks = []
        if c.vowel:
            marks.append({'a': 'فتحة', 'u': 'ضمة', 'i': 'كسرة'}[c.vowel])
        if c.sukun and not c.vowel:
            marks.append('سكون')
        if c.long:
            marks.append('مدّ')
        if c.shadda:
            marks.append('شدة(' + c.shadda + ')')
        if 'UNMARKED' in c.flags:
            marks.append('حركة مستنتجة غير مكتوبة')
        out.append({'idx': c.idx, 'carrier': c.carrier, 'identity': list(c.identity()),
                    'marks': marks, 'flags': sorted(c.flags)})
    return out, None


def _prev_base(nf, i):
    """أقرب حرف أساس قبل الموضع i، متجاوزًا العلامات (مثل مدّ الواو ٓ)."""
    j = i - 1
    while j >= 0 and unicodedata.combining(nf[j]) or (j >= 0 and '\u064B' <= nf[j] <= '\u065F' or nf[j] == '\u0670'):
        j -= 1
    return nf[j] if j >= 0 else ''


def source_record(nf, comps):
    """سجل المصدر: كل حرف من النص مرة واحدة بموضعه. الحرف الممثَّل في الخلايا COMPONENT،
    وما لا تمثله الخلايا SOURCE_ONLY مع صنفه. لا يُحذف شيء، ولا يُنسب تحقيق صوتي لما لم يُمثَّل."""
    covered = {c['text_index'] for c in comps}
    entries = []
    for i, ch in enumerate(nf):
        if i in covered:
            entries.append({'pos': i, 'char': ch, 'status': 'COMPONENT'})
            continue
        if ch == '\u200f' or ch == '\u200e':
            cls = 'DIRECTIONAL_MARK_NON_PHONETIC'
        elif ch == 'ل' and i > 0 and nf[i - 1] in 'ٱاأإ':
            cls = 'ARTICLE_LAM_NOT_IN_CELLS (تُحذف في الخلايا بوصفها شمسية، ولا تُحقَّق صوتيًا)'
        elif ch == 'ا' and _prev_base(nf, i) == 'و':
            cls = 'SILENT_ALIF_NOT_IN_CELLS'
        elif ch == '\u0652' and i > 0 and nf[i - 1] == 'ا':
            cls = 'SUKUN_ON_SILENT_ALIF_NOT_IN_CELLS'
        else:
            cls = 'UNCLASSIFIED_NOT_IN_CELLS'
        entries.append({'pos': i, 'char': ch, 'status': 'SOURCE_ONLY', 'class': cls})
    rebuilt = ''.join(e['char'] for e in sorted(entries, key=lambda e: e['pos']))
    return entries, rebuilt == nf


def syllables(word, cells_raw):
    try:
        cells = build_cells(word)
        sy, residue = syllabify(copy.deepcopy(cells))
    except ValueError as exc:
        return [], [], str(exc)
    return ([{'shape': s['shape'], 'cells': s['cells'], 'valid': s['valid'], 'reason': s['reason'],
              'pending': s.get('pending', [])} for s in sy],
            [str(r[0]) + str(r[1]) for r in residue], None)


def main():
    tsv, sura, ayah, out = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
    os.makedirs(out, exist_ok=True)
    text = None
    for line in open(tsv, encoding='utf-8'):
        s, a, t = line.rstrip('\n').split('\t')
        if s == sura and a == ayah:
            text = t
    if text is None:
        raise SystemExit('الآية غير موجودة')
    raw_tokens = text.split()
    words = join_split_maqsura(raw_tokens)
    rows_bind = MB.load_rows(os.path.join(HERE, '..', 'resources', 'mabniyat_rows.csv'))
    word_rows, cand_rows, part_rows, errors = [], [], [], []
    for i, w in enumerate(words, 1):
        occ = f'{sura}:{ayah}:{i}'
        nf = unicodedata.normalize('NFC', w)
        has_marks = any(ch in MARKCHARS for ch in nf)
        cells, cerr = cells_info(nf)
        if not has_marks:
            status = 'UNVOCALIZED_INPUT'
        elif cells is None:
            # التمييز: رمز غير مدعوم فعلًا، أم خطأ من المحرك على رموز مدعومة
            status = 'UNSUPPORTED_GLYPH' if 'رمز غير مدعوم' in str(cerr) else 'ENGINE_ERROR'
            errors.append(f'{occ} {w}: {cerr}')
        else:
            status = 'ANALYSED'
        sy, residue, serr = syllables(nf, cells) if cells is not None else ([], [], cerr)
        # حفظ المصدر: الحروف المكتوبة بالمكوّنات مقابل النص
        src_ok, src_note = None, ''
        rec, src_only = [], []
        cands = []
        binds = []
        if status == 'ANALYSED':
            comps = P.components(nf)
            rebuilt = U._source(comps)
            missing = [ch for ch in nf if ch not in rebuilt]
            src_ok = rebuilt == nf
            rec, rec_ok = source_record(nf, comps)
            src_only = [e for e in rec if e['status'] == 'SOURCE_ONLY']
            import difflib
            ops = [op for op in difflib.SequenceMatcher(None, nf, rebuilt).get_opcodes() if op[0] != 'equal']
            detail = '; '.join(f"{t}: الأصل={nf[i1:i2]!r} المعروض={rebuilt[j1:j2]!r}" for t, i1, i2, j1, j2 in ops)
            src_note = ('' if src_ok else 'المكوّنات لا تعرض: ' + detail) + (' | ' if (not src_ok and src_only) else '') + ' ; '.join(f"{e['char']}@{e['pos']}={e['class']}" for e in src_only)
            cands = U.unified_candidates(nf)
            for c in cands:
                c['_src_ok'] = (c['prefix'] + c['remainder'] + c['suffix']) == rebuilt
            binds = MB.bind_word(nf, rows_bind)
        word_rows.append({'occurrence_id': occ, 'position': i, 'word_original': w, 'status': status,
                          'cells': cells or [], 'cell_error': cerr or '',
                          'syllables': sy, 'residue': residue, 'syllable_error': serr or '',
                          'source_preserved': (rec_ok if status == 'ANALYSED' else None), 'source_note': src_note,
                          'source_components_only': src_ok, 'source_record': rec, 'source_only': src_only,
                          'candidates': cands, 'bindings': binds,
                          'counts': dict(collections.Counter(c['verdict'] for c in cands))})
        for c in cands:
            cand_rows.append({'occurrence_id': occ, 'word': w, 'candidate_id': c['id'], 'kind': c['kind'],
                              'prefix': c['prefix'], 'remainder': c['remainder'], 'suffix': c['suffix'],
                              'verdict': c['verdict'], 'reasons': ' | '.join(c['reasons']),
                              'pending': ' | '.join(c['pending']), 'partition_ok': c.get('partition_ok'),
                              'source_split_ok': c['_src_ok']})
        for b in binds:
            part_rows.append(dict(b, occurrence_id=occ, word=w))
    # الأعداد
    cnt_status = collections.Counter(r['status'] for r in word_rows)
    cnt_verdict = collections.Counter(c['verdict'] for c in cand_rows)
    cnt_bind = collections.Counter(p['binding_status'] for p in part_rows)
    summary = {
        'sura': sura, 'ayah': ayah, 'raw_tokens': len(raw_tokens), 'words_after_join': len(words),
        'word_status': dict(cnt_status), 'candidates_total': len(cand_rows), 'candidates_by_verdict': dict(cnt_verdict),
        'parts_total': len(part_rows), 'parts_by_binding_status': dict(cnt_bind),
        'identity_matches': cnt_bind.get('IDENTITY_MATCH', 0),
        'out_of_current_coverage': cnt_bind.get('OUT_OF_CURRENT_COVERAGE', 0),
        'candidates_deferred_open': cnt_verdict.get('OPEN', 0),
        'candidates_rejected': cnt_verdict.get('REJECTED', 0),
        'candidates_not_proposed': cnt_verdict.get('NOT_PROPOSED', 0),
        'source_not_preserved_words': [r['occurrence_id'] for r in word_rows if r['source_preserved'] is False],
        'errors': errors, 'LICENSED': 0,
        'note': 'لا تُعد OPEN ولا IDENTITY_MATCH تقشيرًا مرخّصًا. الحكم بنيوي وتجريبي.',
    }
    json.dump({'summary': summary, 'words': word_rows}, open(os.path.join(out, 'ayah_matrix.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=2, default=str)
    with open(os.path.join(out, 'words.csv'), 'w', encoding='utf-8', newline='') as f:
        wr = csv.writer(f)
        wr.writerow(['occurrence_id', 'position', 'word_original', 'status', 'syllables', 'residue', 'source_preserved',
                     'source_note', 'candidates_open', 'candidates_rejected', 'candidates_not_proposed', 'errors'])
        for r in word_rows:
            wr.writerow([r['occurrence_id'], r['position'], r['word_original'], r['status'],
                         ' . '.join(f"{s['shape']}{s['cells']}" for s in r['syllables']),
                         ' '.join(r['residue']), r['source_preserved'], r['source_note'],
                         r['counts'].get('OPEN', 0), r['counts'].get('REJECTED', 0), r['counts'].get('NOT_PROPOSED', 0),
                         r['cell_error'] or r['syllable_error']])
    cand_cols = list(cand_rows[0]) if cand_rows else ['occurrence_id']
    with open(os.path.join(out, 'candidates.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cand_cols); w.writeheader(); w.writerows(cand_rows)
    part_cols = []
    for p in part_rows:
        for k in p:
            if k not in part_cols:
                part_cols.append(k)
    with open(os.path.join(out, 'parts_bindings.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=part_cols); w.writeheader(); w.writerows(part_rows)
    json.dump(summary, open(os.path.join(out, 'summary.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    render_html(out, summary, word_rows)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def esc(x):
    return html.escape(str(x))


def render_html(out, summary, word_rows):
    V = {'OPEN': 'مؤجّل (مفتوح بسبب معلّق، ليس ترخيصًا)', 'REJECTED': 'مرفوض (قاعدة صلبة)',
         'NOT_PROPOSED': 'غير مطروح (خارج الأهلية التجريبية)', 'NO_AFFIX_PROPOSAL': 'الوجه بلا تقشير'}
    B = {'IDENTITY_MATCH': 'مطابقة هوية (صورة فقط)', 'OUT_OF_CURRENT_COVERAGE': 'خارج التغطية الحالية',
         'NO_MATCH': 'لا مطابقة في المورد', 'UNVOCALIZED_PART': 'حركة مستنتجة (لا مطابقة)',
         'UNSUPPORTED_PART_GLYPH': 'رمز غير مدعوم في الجزء'}
    h = ['<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><title>البقرة 282</title>',
         '<style>body{font-family:system-ui,Arial;margin:16px;background:#fbfbf8;color:#222}',
         'table{border-collapse:collapse;width:100%;margin:8px 0;font-size:14px}',
         'th,td{border:1px solid #ccc;padding:4px 6px;vertical-align:top}th{background:#eee}',
         '.w{font-size:22px;font-family:"Traditional Arabic",serif}.m{background:#fff3cd}.e{background:#f8d7da}',
         'details{margin:6px 0}summary{cursor:pointer;font-weight:bold}</style></head><body>',
         '<h1>سورة البقرة، الآية 282 (آية الدَّين)</h1>',
         f'<p>المصدر: quran_hafs.tsv، بصمته في الملف SHA256SUMS. التحليل تجريبي؛ لا ترخيص لتقشير. '
         f'الكلمات بعد الدمج: {summary["words_after_join"]} (قبل الدمج: {summary["raw_tokens"]}).</p>',
         '<h2>الملخص</h2><table>']
    rows = [('كلمات الآية (بعد الدمج)', summary['words_after_join']),
            ('الفرضيات الكلية', summary['candidates_total']),
            ('مؤجّلة (مفتوحة بسبب معلّق)', summary['candidates_deferred_open']),
            ('مرفوضة بقاعدة صلبة', summary['candidates_rejected']),
            ('غير مطروحة (خارج الأهلية التجريبية)', summary['candidates_not_proposed']),
            ('أجزاء مفحوصة بالمورد', summary['parts_total']),
            ('مطابقات هوية (صورة فقط)', summary['identity_matches']),
            ('خارج التغطية الحالية (أجزاء)', summary['out_of_current_coverage']),
            ('أخطاء الرموز غير المدعومة', len(summary['errors'])),
            ('LICENSED', summary['LICENSED'])]
    for k, v in rows:
        h.append(f'<tr><th>{esc(k)}</th><td>{esc(v)}</td></tr>')
    h.append('</table><h2>الكلمات</h2>')
    h.append('<table><tr><th>الوقوع</th><th>الكلمة الأصلية</th><th>المقاطع</th><th>الفرضيات (مؤجّل / مرفوض / غير مطروح)</th><th>الأخطاء والحدود</th></tr>')
    for r in word_rows:
        cls = 'e' if r['status'] != 'ANALYSED' else ''
        sy = ' . '.join(f"{s['shape']}" + str(s['cells']) for s in r['syllables']) or '—'
        c = r['counts']
        err = esc(r['cell_error'] or r['syllable_error'] or r['source_note'] or '')
        if r['status'] == 'UNVOCALIZED_INPUT':
            err = 'نص غير مشكول: لا يُحكم عليه'
        h.append(f'<tr class="{cls}"><td>{esc(r["occurrence_id"])}</td><td class="w">{esc(r["word_original"])}</td>'
                 f'<td>{esc(sy)}</td><td>{c.get("OPEN",0)} / {c.get("REJECTED",0)} / {c.get("NOT_PROPOSED",0)}</td>'
                 f'<td>{err}</td></tr>')
    h.append('</table><h2>التفاصيل لكل كلمة</h2>')
    for r in word_rows:
        h.append(f'<details><summary>{esc(r["occurrence_id"])}: <span class="w">{esc(r["word_original"])}</span> — {esc(r["status"])}</summary>')
        if r['cells']:
            h.append('<h4>الخلايا</h4><table><tr><th>#</th><th>الحامل</th><th>الهوية</th><th>العلامات</th></tr>')
            for cc in r['cells']:
                h.append(f'<tr><td>{cc["idx"]}</td><td>{esc(cc["carrier"])}</td><td>{esc(cc["identity"])}</td><td>{esc("، ".join(cc["marks"]))}</td></tr>')
            h.append('</table>')
        if r['candidates']:
            h.append('<h4>الفرضيات (مؤجّلة ≠ مرخّصة)</h4><table><tr><th>المرشح</th><th>السابقة</th><th>الباقي</th><th>اللاحقة</th><th>الحكم</th><th>السبب / المعلّق</th><th>حفظ المصدر</th></tr>')
            for c in r['candidates']:
                why = ' | '.join(c['reasons'] + c['pending'])
                ok = 'مطابق' if c.get('_src_ok') else 'لم يطابق'
                h.append(f'<tr><td>{esc(c["id"])}</td><td class="w">{esc(c["prefix"]) or "—"}</td><td class="w">{esc(c["remainder"])}</td>'
                         f'<td class="w">{esc(c["suffix"]) or "—"}</td><td>{esc(V.get(c["verdict"], c["verdict"]))}</td>'
                         f'<td>{esc(why)}</td><td>{ok}</td></tr>')
            h.append('</table>')
        if r['bindings']:
            h.append('<h4>مطابقات المبنيات</h4><table><tr><th>المرشح</th><th>الجزء</th><th>الحالة</th><th>الملف:الصف</th><th>الهوية المطابقة</th><th>الشروط المفقودة</th></tr>')
            for b in r['bindings']:
                src = f"{b['source_file']}:{b['row_id']}" if b['source_file'] else '—'
                h.append(f'<tr><td>{esc(b["candidate_id"])}</td><td>{esc(b["part"])} {esc(b["part_raw"])}</td>'
                         f'<td>{esc(B.get(b["binding_status"], b["binding_status"]))}</td><td>{esc(src)}</td>'
                         f'<td>{esc(b["entry_headword"]) or "—"}</td><td>{esc(b["conditions_missing"])}</td></tr>')
            h.append('</table>')
        h.append('</details>')
    h.append('<h2>أخطاء وحدود</h2><ul>')
    for e in summary['errors']:
        h.append(f'<li>{esc(e)}</li>')
    h.append('<li>لا ترخيص في أي مخرج. الوظيفة والتوافق مع المضيف غير مفحوصين.</li>')
    h.append('</ul></body></html>')
    open(os.path.join(out, 'ayah_282.html'), 'w', encoding='utf-8').write('\n'.join(h))


if __name__ == '__main__':
    main()
