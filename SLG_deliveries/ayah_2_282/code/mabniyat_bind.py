# -*- coding: utf-8 -*-
"""ربط فرضيات المسار الموحّد بمورد المبنيات (CSV المولَّد من 02_mabniyat).

التسلسل: المصدر المشكول ← الخلايا والمقاطع ← فرضية الجزء والحدّ ← مطابقة المورد ← فحص الشروط والموانع.
- المطابقة: صورة الجزء المشكول كما هي في المصدر = صورة المدخل المشكولة (نصًّا)، ثم مطابقة الخلايا بهويتها.
- وجود المدخل ليس ترخيصًا للنزع. غيابه من مورد غير معلَن التغطية ليس رفضًا.
- الشروط المتحققة والمفقودة تُسجَّل لكل جزء. لا حالة LICENSED في هذا الربط.
الاستعمال: python3 mabniyat_bind.py <rows.csv> <code_dir> <quran_hafs.tsv> <sura> <out_dir>
"""
import csv, json, os, sys, unicodedata

ROWS, CODE, TSV, SURA, OUT = sys.argv[1:6] if len(sys.argv) >= 6 else (None,) * 5
if CODE:
    sys.path.insert(0, CODE)
from gate import build_cells, MARKCHARS
from dagger_normalize import join_split_maqsura
import unified_candidates as U


def load_rows(path):
    return list(csv.DictReader(open(path, encoding='utf-8')))


def identities(raw):
    """هوية الخلايا، أو None إن كان الجزء غير مدعوم أو فيه حركة مستنتجة (UNMARKED).
    الحركة المستنتجة (سكون بلا علامة مكتوبة) لا تُعدّ هوية: القرار على المكتوب فقط."""
    try:
        cells = build_cells(raw)
    except ValueError:
        return None
    if any('UNMARKED' in c.flags for c in cells):
        return None
    return tuple(c.identity() for c in cells)


def match_part(raw, rows, role, ident=None):
    """→ (حالة، الصف، الصفوف المعزولة بالصورة نفسها). المطابقة بالهوية (الحامل والحركة والسكون والطول)
    داخل الدور نفسه؛ الصورة السطحية (مثل السكون الصغير ۡ مقابل ْ) تُسجَّل ولا تُقارَن."""
    raw_n = unicodedata.normalize('NFC', raw)
    if ident is None:
        ident = identities(raw_n)
    if ident is None:
        try:
            build_cells(raw_n)
            return 'UNVOCALIZED_PART', None, []     # حركة مستنتجة أو فراغ في الجزء: لا مطابقة
        except ValueError:
            return 'UNSUPPORTED_PART_GLYPH', None, []
    isolated = [r['source_file'] + ':' + r['row_id'] + ':' + r['isolate_reason']
                for r in rows if r['usable'] != 'True' and r['record_type'] in ('ENTRY', 'EXTRACTED_FORM')
                and identities(r['headword']) == ident and r['role'] == role]
    for r in rows:
        if r['usable'] == 'True' and r['role'] == role and identities(r['headword']) == ident:
            return 'IDENTITY_MATCH', r, isolated
    return 'NO_MATCH', None, isolated


# مداخل لا تدخل إلا على الأسماء، بحسب الاستعمال المعلن من المالك (لا يذكرها المورد نفسه).
NAME_ONLY_PREFIX_ENTRIES = {'تَ': 'تاء القسم تدخل على الاسم'}
VERB_PREFIX_BASE = {'أ', 'ن', 'ي', 'ت', 'س'}
# قاعدة المالك: تاء القسم لا تدخل إلا على لفظ الجلالة (اسم)، وتاء المضارعة لا تدخل إلا على الفعل.
# فيها: كل تاء قبل لفظ الجلالة تُعد استعمالًا مرفوضًا، وتاء القسم على غير الجلالة مرفوضة.
OATH_HOST_SKELETON = 'الله'
TA_BASE = 'ت'


def _skeleton(s):
    s = unicodedata.normalize('NFC', s).replace('ٱ', 'ا')
    return ''.join(ch for ch in s if unicodedata.category(ch) not in ('Mn', 'Mc', 'Me') and ch.isalpha())


def _is_allah_host(host):
    return _skeleton(host).startswith(OATH_HOST_SKELETON)


def function_check(part, role, row, raw='', host=None):
    """توافق فئة المدخل مع دور الجزء. لا يشهد للوظيفة؛ يسجّل الصورة فقط أو تعارض الدور.
    host: بقية الكلمة بعد السابقة؛ إن أُعطيت تُفحص قاعدة تاء القسم وتاء المضارعة."""
    if row is None:
        return 'NO_ENTRY'
    src = row['source_file']
    if role == 'PREFIX':
        base = next((ch for ch in unicodedata.normalize('NFC', raw) if ch not in MARKCHARS and ch != 'ٱ'), '')
        hw = unicodedata.normalize('NFC', row['headword'])
        if host is None and hw in NAME_ONLY_PREFIX_ENTRIES:
            return 'FORM_ONLY:AMBIGUOUS_PREFIX_NO_HOST (تَ قد تكون قسمًا أو مضارعة؛ يلزم المضيف)'
        if host is not None:
            allah = _is_allah_host(host)
            if hw in NAME_ONLY_PREFIX_ENTRIES:
                if not allah:
                    return 'USAGE_CONFLICT: تاء القسم لا تدخل إلا على لفظ الجلالة، والمضيف ليس كذلك (المرشح سابقة فعلية)'
                return 'FORM_ONLY:OATH_PARTICLE_HOST_IS_ALLAH'
            if base == TA_BASE and allah:
                return 'USAGE_CONFLICT: تاء المضارعة لا تدخل إلا على الفعل، والمضيف لفظ الجلالة (اسم)'
        if src == 'preposition_meanings.json':
            return 'FORM_ONLY:PREPOSITION_ENTRY_FOR_PREFIX_SLOT (لا يحسم وظيفة الزائدة)'
        if src == 'coordinating_conjunctions.json':
            return 'FORM_ONLY:COORDINATING_ENTRY_FOR_PREFIX_SLOT (لا يحسم وظيفة الزائدة)'
    if role == 'SUFFIX':
        return 'FORM_ONLY:ATTACHED_PRONOUN_ENTRY (لا يحسم التوافق مع المضيف)'
    return 'UNKNOWN_CATEGORY'


def _cells_text(raw):
    ids = identities(raw)
    if ids is None:
        return 'UNSUPPORTED'
    return ' '.join(f'{x[0]}{x[1] or ""}{"ْ" if x[2] else ""}{"*" if x[3] == 2 else ""}' for x in ids)


def bind_word(word, rows):
    out = []
    for c in U.unified_candidates(word):
        if c['verdict'] == 'NO_AFFIX_PROPOSAL':
            continue
        for part in ('prefix', 'suffix'):
            raw = c[part]
            if not raw:
                continue
            role = 'SUFFIX' if part == 'suffix' else 'PREFIX'
            owners = c['prefix_owners' if part == 'prefix' else 'suffix_owners']
            part_cells = [x for x in build_cells(word) if x.idx in owners]
            if any('SHADDA_SPLIT' in x.flags for x in part_cells):
                ident_part = 'SHADDA'          # حدّ تغطية معلن للمطابقة الحالية، لا منع لغوي عام
            elif any('UNMARKED' in x.flags for x in part_cells):
                ident_part = None
            else:
                ident_part = tuple(x.identity() for x in part_cells)
            if ident_part == 'SHADDA':
                status, row, isolated = 'OUT_OF_CURRENT_COVERAGE', None, []
            elif ident_part is None:
                status, row, isolated = 'UNVOCALIZED_PART', None, []
            else:
                status, row, isolated = match_part(raw, rows, role, ident=ident_part)
            cond_met = ['SOURCE_VOCALIZED', 'ROLE_' + role] if any(ch in 'ًٌٍَُِّْ' for ch in raw) else []
            cond_missing = []
            if row is not None:
                cond_met += ['ENTRY_USABLE', 'IDENTITY_MATCH']
                cond_missing.append('ENTRY_CATEGORY_AGREES_WITH_CANDIDATE_CLASS')
            else:
                cond_missing.append('ENTRY_USABLE')
            if status == 'OUT_OF_CURRENT_COVERAGE':
                cond_missing.append('SHADDA_DERIVED_CELL_COVERAGE_DECLARED')
            cond_missing += ['FUNCTION_RULE_DOCUMENTED', 'HOST_COMPAT_DOCUMENTED', 'RESOURCE_COMPLETENESS_DECLARED']
            out.append({'part': part, 'part_raw': raw, 'candidate_id': c['id'], 'unified_verdict': c['verdict'],
                        'cells': _cells_text(raw),
                        'part_ids': ';'.join(c['prefix_ids'] if part == 'prefix' else c['suffix_ids']),
                        'entry_headword': row['headword'] if row else '', 'entry_category': row['category'] if row else '',
                        'surface_equal': (row['headword'] == unicodedata.normalize('NFC', raw)) if row else '',
                        'function_check': function_check(part, role, row, raw, host=(c['remainder'] if part == 'prefix' else None)),
                        'binding_status': status, 'source_file': row['source_file'] if row else '',
                        'row_id': row['row_id'] if row else '', 'row_sha256': row['row_sha256'] if row else '',
                        'isolated_same_headword': ' ; '.join(isolated),
                        'conditions_met': ' ; '.join(cond_met), 'conditions_missing': ' ; '.join(cond_missing)})
    return out


def main():
    rows = load_rows(ROWS)
    os.makedirs(OUT, exist_ok=True)
    table = []
    for line in open(TSV, encoding='utf-8'):
        if not line.strip():
            continue
        s, ay, text = line.rstrip('\n').split('\t')
        if s != SURA:
            continue
        for i, w in enumerate(join_split_maqsura(text.split()), 1):
            try:
                bound = bind_word(w, rows)
            except ValueError as exc:            # رمز غير مدعوم: لا تخمين ولا ربط
                table.append({'occurrence_id': f'{s}:{ay}:{i}', 'word': w, 'candidate_id': '', 'part': '',
                              'part_raw': '', 'unified_verdict': '', 'binding_status': 'UNSUPPORTED_GLYPH',
                              'source_file': '', 'row_id': '', 'row_sha256': '', 'isolated_same_headword': '',
                              'conditions_met': '', 'conditions_missing': str(exc)[:120]})
                table[-1]['part'] = 'WORD'; table[-1]['binding_status'] = 'UNSUPPORTED_WORD_GLYPH'
                continue
            for b in bound:
                b.update({'occurrence_id': f'{s}:{ay}:{i}', 'word': w})
                table.append(b)
    if table:
        with open(os.path.join(OUT, 'binding_parts.tsv'), 'w', encoding='utf-8', newline='') as f:
            wr = csv.DictWriter(f, fieldnames=list(table[0]), delimiter='\t'); wr.writeheader(); wr.writerows(table)
    import collections
    summary = collections.Counter(t['binding_status'] for t in table)
    summary['parts'] = len(table)
    summary['LICENSED'] = 0
    json.dump(dict(summary), open(os.path.join(OUT, 'binding_summary.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print(json.dumps(dict(summary), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
