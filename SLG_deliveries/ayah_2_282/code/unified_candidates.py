# -*- coding: utf-8 -*-
"""المسار الموحَّد (v3): توليد الفرضيات من حدود الخلايا، مع فصل أهلية الاقتراح عن توثيق الوظيفة.

المفاهيم:
- أهلية الاقتراح (eligibility): هل يجوز طرح هذا الجزء كسابقة أو لاحقة؟ تُحسب بهوية الجزء المشكول كاملًا
  (الحامل والحركة والسكون والطول)، من جداول تجريبية معلنة. ما لا يُطرح لا يُحكم عليه: NOT_PROPOSED.
- وظيفة الجزء بعد طرحه: قاعدة توثيق لاحقة، تبقى PENDING حتى توثّق.
- الرفض لا يصدر إلا من قاعدة صلبة مسجّلة وخاصة بالفرضية:
  (أ) قطع داخل شدة واحدة، (ب) تنوين يسبق ضميرًا متصلًا.
- المدّ داخل الجزء المنزوع يحتاج دليل نطاق، فيبقى PENDING.
- عرض الكلمة: المصدر (الحرف الأصلي والحركات والشدة) فقط. الخلايا المشتقة تمثيل داخلي، لا تُطبع.
"""
import copy
from gate import build_cells, syllabify, MARKCHARS
import structural_probe as P

VERB_PREFIX_CARRIERS = {'أ', 'ن', 'ي', 'ت', 'س'}      # جدول تجريبي للأهلية (هوية الحامل، لا الحروف المجردة)
NOUN_PROCLITIC_CARRIERS = {'و', 'ف', 'ب', 'ل', 'ك'}    # جدول تجريبي للأهلية
ARTICLE_CARRIERS = {'ل'}                              # ال: تُعالج بوظيفة مستقلة (انظر الحدود)


def _sort_key(c):
    return (c['text_index'], 0 if c['kind'] != 'DERIVED_LETTER' else 1, c['id'])


def _groups(comps):
    by = {}
    for c in sorted(comps, key=_sort_key):
        by.setdefault(c['owner_cell'], []).append(c)
    return [by[k] for k in sorted(by)]


def _source(comps):
    """عرض المصدر: الحروف الأصلية والعلامات بمواضعها، دون الخلايا المشتقة."""
    return ''.join(c['char'] for c in sorted(comps, key=_sort_key) if c['kind'] != 'DERIVED_LETTER')


def _check_partition(all_comps, parts):
    ids = [c['id'] for p in parts for c in p]
    return sorted(ids) == sorted(c['id'] for c in all_comps) and len(ids) == len(set(ids))


def _prefix_eligibility(cells, pre):
    """أهلية اقتراح السابقة بهوية الجزء المشكول كاملًا. → (حالة، سبب)."""
    owners = sorted({c['owner_cell'] for c in pre})
    pcells = [c for c in cells if c.idx in owners]
    if len(pcells) > 1:
        return 'NOT_PROPOSED', 'COMPOSITION_RULE_NOT_IMPLEMENTED: تركيب سابقتين يحتاج قواعد ترتيب وتوافق'
    c = pcells[0]
    if c.long:
        return 'NOT_PROPOSED', 'PREFIX_WITH_MADD_NOT_IN_TABLE: المدّ داخل الجزء لا يدخل جدول الأهلية التجريبي'
    if c.carrier in VERB_PREFIX_CARRIERS:
        return 'ELIGIBLE', 'VERB_PREFIX_TABLE_EXPERIMENTAL'
    if c.carrier in NOUN_PROCLITIC_CARRIERS and c.vowel is not None:
        return 'ELIGIBLE', 'NOUN_PROCLITIC_TABLE_EXPERIMENTAL'
    return 'NOT_PROPOSED', 'NOT_IN_ELIGIBILITY_TABLE: الجزء المشكول خارج الجدول التجريبي؛ لا يُطرح ولا يُرفض'


def _suffix_eligibility(cells, suf, kind):
    if kind == 'WAW':
        return 'ELIGIBLE', 'WAW_RANGE_FORM'
    owners = sorted({c['owner_cell'] for c in suf})
    scells = [c for c in cells if c.idx in owners]
    ids = tuple(c.identity() for c in scells)
    if any(e['type'] == 'cell' and e['ids'] == ids for e in P.PARADIGM['entries']):
        return 'ELIGIBLE', 'RESOURCE_IDENTITY_MATCH'
    return 'NOT_PROPOSED', 'NOT_IN_RESOURCE_IDENTITY: الهوية المشكولة غير موجودة في المورد التجريبي'


def _cand(cells, comps, pre, mid, suf, kind):
    """مرشح مُطروح (أهل للاقتراح). الحكم: OPEN مع أسباب الوظيفة المعلّقة، أو REJECTED بقاعدة صلبة."""
    reasons, pending, checks = [], [], {}
    if pre:
        checks['PREFIX_ELIGIBILITY'], why = _prefix_eligibility(cells, pre)[1], None
        pending.append('PREFIX_FUNCTION_NEEDS_SOURCE: وظيفة السابقة لم تُوثَّق بعد')
    if suf:
        pending.append('SUFFIX_FUNCTION_NEEDS_SOURCE: وظيفة اللاحقة لم تُوثَّق بعد')
    if any(c.long for c in cells if c.idx in {x['owner_cell'] for x in pre + suf}):
        pending.append('MADD_REMOVAL_NEEDS_SCOPE_EVIDENCE: المدّ داخل الجزء المنزوع يحتاج دليل نطاق')
    cell_idx = [c.idx for c in cells]
    for comp in ([pre[-1]] if pre else []) + ([suf[0]] if suf else []):
        pos = cell_idx.index(comp['owner_cell'])
        if pos > 0 and P._cut_inside_shadda(cells, pos):
            reasons.append('CUT_INSIDE_SHADDA: قطع داخل شدة واحدة')
    if suf and kind == 'CELL' and mid:
        last_letter = [c for c in mid if c['kind'] == 'LETTER'][-1]
        host = [c for c in cells if c.idx == last_letter['owner_cell']][0]
        if host.tanwin and any(e['type'] == 'cell' and e['ids'] == tuple(c.identity() for c in cells if c.idx in {x['owner_cell'] for x in suf}) for e in P.PARADIGM['entries']):
            reasons.append('NO_TANWIN_BEFORE_PRONOUN: المضيف منوّن، والتنوين دليل اسمية معلن')
    checks['REMAINDER_PRONOUNCEABLE_ALONE'] = 'NOT_JUDGED'
    return {
        'kind': kind,
        'prefix': _source(pre), 'remainder': _source(mid), 'suffix': _source(suf),
        'prefix_ids': [c['id'] for c in pre], 'remainder_ids': [c['id'] for c in mid],
        'suffix_ids': [c['id'] for c in suf],
        'prefix_owners': sorted({c['owner_cell'] for c in pre}), 'suffix_owners': sorted({c['owner_cell'] for c in suf}),
        'verdict': 'REJECTED' if reasons else 'OPEN',
        'reasons': reasons, 'pending': sorted(set(pending)), 'checks': checks,
    }


def _not_proposed(pre, mid, suf, kind, why):
    return {'kind': kind, 'prefix': _source(pre), 'remainder': _source(mid), 'suffix': _source(suf),
            'prefix_ids': [c['id'] for c in pre], 'remainder_ids': [c['id'] for c in mid],
            'suffix_ids': [c['id'] for c in suf],
            'prefix_owners': sorted({c['owner_cell'] for c in pre}), 'suffix_owners': sorted({c['owner_cell'] for c in suf}),
            'verdict': 'NOT_PROPOSED', 'reasons': [why],
            'pending': [], 'checks': {'REMAINDER_PRONOUNCEABLE_ALONE': 'NOT_JUDGED'}}


def unified_candidates(word):
    """كل تقسيمات الحدود: OPEN / REJECTED للمطروح، وNOT_PROPOSED لغير المؤهَّل (مسجّل، لا يُحكم عليه)."""
    cells = build_cells(word)
    comps = P.components(word)
    if not comps:
        return []
    groups = _groups(comps)
    n = len(groups)
    out = []
    for p in range(0, min(2, n) + 1):
        for s in range(0, min(3, n) + 1):
            if p + s >= n and not (p == 0 and s == 0):
                continue
            pre = [c for g in groups[:p] for c in g]
            suf = [c for g in groups[n - s:] for c in g] if s else []
            mid = [c for g in groups[p:n - s] for c in g]
            if not any(c['kind'] == 'LETTER' for c in mid):
                continue
            if p == 0 and s == 0:
                cand = {'kind': 'CELL', 'prefix': '', 'remainder': _source(mid), 'suffix': '',
                        'prefix_ids': [], 'remainder_ids': [c['id'] for c in mid], 'suffix_ids': [],
                        'verdict': 'NO_AFFIX_PROPOSAL', 'reasons': [], 'pending': [], 'checks': {}}
            else:
                ok = True
                why = []
                if pre:
                    st, r = _prefix_eligibility(cells, pre)
                    if st != 'ELIGIBLE':
                        ok = False; why.append(r)
                if suf:
                    st, r = _suffix_eligibility(cells, suf, 'CELL')
                    if st != 'ELIGIBLE':
                        ok = False; why.append(r)
                cand = _cand(cells, comps, pre, mid, suf, 'CELL') if ok else _not_proposed(pre, mid, suf, 'CELL', ' | '.join(why))
            cand['partition_ok'] = _check_partition(comps, [pre, mid, suf])
            cand['id'] = f'P{p}S{s}'
            out.append(cand)
    madd = [c for c in comps if c['kind'] == 'MADD']
    sil = [c for c in comps if c['kind'] == 'SILENT_ALIF']
    if madd and sil and madd[-1]['char'] == 'و' and sil[-1]['text_index'] > madd[-1]['text_index']:
        tail = {madd[-1]['text_index'], sil[-1]['text_index']}
        suf = [c for c in comps if c['text_index'] >= madd[-1]['text_index'] and
               (c['kind'] in ('MADD', 'SILENT_ALIF') or (c['kind'] == 'MARK' and c.get('attached_to') in tail))]
        ids = {c['id'] for c in suf}
        mid = [c for c in comps if c['id'] not in ids]
        cand = _cand(cells, comps, [], mid, suf, 'WAW')
        cand['partition_ok'] = _check_partition(comps, [mid, suf])
        cand['id'] = 'WAW'
        out.append(cand)
    return out
