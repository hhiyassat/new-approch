# -*- coding: utf-8 -*-
"""توليد CSV من حزمة المبنيات الأصلية (02_mabniyat). قابل لإعادة التوليد: نفس المدخل = نفس المخرج.

الاستعمال: python3 build_mabniyat_csv.py <extracted_dir> <out.csv>
الأعمدة: source_file, row_id, row_sha256, record_type, headword, headword_field, has_harakat,
         usable, isolate_reason, al_bab_id
- record_type: ENTRY (مدخل له صورة مشكولة)، RULE (قاعدة/حكم)، DESCRIPTIVE (وصف أو مثال فقط).
- usable: ENTRY صالح للمطابقة فقط إذا كان مشكولًا، وليس نثرًا، وليس مكرّرًا بتصنيف مختلف.
- isolate_reason: سبب عزل الصف عن المطابقة (لا يُحذف).
"""
import csv, hashlib, json, os, re, sys, unicodedata

HEADWORD_FIELDS = ['pronoun', 'pronoun_form', 'tool', 'particle', 'letter', 'adverb', 'preposition',
                   'copulative_particle', 'form', 'name', 'subject']
RULE_FIELDS = ['statement', 'rule_when_connected', 'effect_on_conjugation', 'condition', 'build_mark',
               'definition', 'description', 'title']
HARAKAT = re.compile('[ً-ْٰ]')


VOWEL_MARKS = set('\u064B\u064C\u064D\u064E\u064F\u0650')   # تنوين وحركات قصيرة
def malformed(text):
    """حرف أساس واحد عليه أكثر من حركة صوتية، أو سكون مع حركة صوتية."""
    count = 0; sukun = False
    for ch in text:
        if ch == ' ':
            count = 0; sukun = False; continue
        if ch in VOWEL_MARKS:
            count += 1
        elif ch == '\u0652':
            sukun = True
        elif not HARAKAT.match(ch):
            if count > 1 or (count >= 1 and sukun):
                return True
            count = 0; sukun = False
    return count > 1 or (count >= 1 and sukun)


PROCLITIC_FILES = {'preposition_meanings.json', 'coordinating_conjunctions.json'}   # حروف تُوصَل بما بعدها
def role_of(fname, row):
    """دور الصف في الربط: SUFFIX (ضمير متصل)، أو PREFIX (حرف يُوصَل بالكلمة)، أو WORD (كلمة مستقلة فقط)."""
    cat = str(row.get('category', '') or '')
    if fname in ('pronouns_classification.json', 'hidden_pronouns.json') and 'متصل' in cat:
        return 'SUFFIX'
    if fname in PROCLITIC_FILES:
        return 'PREFIX'
    return 'WORD'


def canon(row):
    return hashlib.sha256(json.dumps(row, ensure_ascii=False, sort_keys=True).encode('utf-8')).hexdigest()


def headword(row):
    for f in HEADWORD_FIELDS:
        v = row.get(f)
        if isinstance(v, str) and v.strip():
            return f, unicodedata.normalize('NFC', v.strip())
    return None, ''


def build(ext_dir):
    rows = []
    for fname in sorted(os.listdir(ext_dir)):
        raw = open(os.path.join(ext_dir, fname), 'rb').read()
        doc = json.loads(raw.decode('utf-8'))
        data = doc['data'] if isinstance(doc, dict) and 'data' in doc else doc
        for r in data:
            field, hw = headword(r)
            rtype = 'DESCRIPTIVE'
            if hw:
                rtype = 'ENTRY'
            elif any(r.get(f) for f in RULE_FIELDS):
                rtype = 'RULE'
            has_h = bool(HARAKAT.search(hw)) if hw else False
            reason = ''
            if rtype == 'ENTRY':
                if not has_h:
                    reason = 'UNVOCALIZED_HEADWORD'
                elif re.search(r'[:()\[\]،]', hw) or len(hw.split()) > 2:
                    reason = 'PROSE_IN_HEADWORD'
                elif malformed(hw):
                    reason = 'MALFORMED_HARAKAT: حركتان متعارضتان على حرف واحد'
            rows.append({'source_file': fname, 'row_id': str(r.get('id', '')), 'row_sha256': canon(r),
                         'record_type': rtype, 'headword': hw, 'headword_field': field or '',
                         'has_harakat': has_h, 'isolate_reason': reason,
                         'al_bab_id': str(r.get('al_bab_althani_id', '')),
                         'role': role_of(fname, r), 'category': str(r.get('category', '') or '')})
    # تكرار الصورة المشكولة بتصنيف مختلف: يُعزل الصف المكرّر لا الأول
    seen = {}
    for x in rows:
        if x['record_type'] == 'ENTRY' and not x['isolate_reason']:
            key = x['headword']
            if key in seen and seen[key]['source_file'] != x['source_file']:
                x['isolate_reason'] = 'DUP_HEADWORD_OTHER_FILE:' + seen[key]['source_file']
            else:
                seen.setdefault(key, x)
    # استخراج صور متصلة مصرَّح بها في نثر المدخل: الحرف مذكور في العنوان، والصورة هي آخر كلمة في المثال
    # (موضع الاستخراج). تُعزل بسبب EXTRACTED_REVIEW_REQUIRED: مرشحة لا مدخلًا، وتحتاج مراجعة لغوية.
    LABELS = {'الهَاءُ': 'ه', 'الكَافُ': 'ك'}
    extracted = []
    for fn in sorted(os.listdir(ext_dir)):
        if fn != 'pronouns_classification.json':
            continue
        doc = json.loads(open(os.path.join(ext_dir, fn), 'rb').read().decode('utf-8'))
        for r in doc['data']:
            label = str(r.get('pronoun', '') or '')
            key = next((k for k in LABELS if label.startswith(k)), None)
            ex = str(r.get('example', '') or '').split()
            if not key or not ex:
                continue
            tok = ex[-1]
            base = [ch for ch in tok if ch in 'ءأإآؤئابتثجحخدذرزسشصضطظعغفقكلمنهوي' and ch not in ' ']
            if not base or base[-1] != LABELS[key]:
                continue
            i = tok.rfind(base[-1]) + 1
            form = base[-1] + ''.join(ch for ch in tok[i:] if ch in '\u064B\u064C\u064D\u064E\u064F\u0650\u0651\u0652')
            extracted.append({'source_file': fn, 'row_id': str(r.get('id', '')), 'row_sha256': canon(r),
                              'record_type': 'EXTRACTED_FORM', 'headword': unicodedata.normalize('NFC', form),
                              'headword_field': 'example_last_token', 'has_harakat': True,
                              'isolate_reason': 'EXTRACTED_REVIEW_REQUIRED', 'al_bab_id': str(r.get('al_bab_althani_id', '')),
                              'role': 'SUFFIX', 'category': str(r.get('category', '') or ''), 'usable': False,
                              'extraction_site': f'pronouns_classification.json:id={r.get("id")}:field=example:token={tok}'})
    for x in rows:
        x['usable'] = x['record_type'] == 'ENTRY' and not x['isolate_reason']
    rows.extend(extracted)
    return rows


def write_csv(rows, out):
    cols = []
    for r in rows:
        for k in r:
            if k not in cols:
                cols.append(k)
    with open(out, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader(); w.writerows(rows)


if __name__ == '__main__':
    ext, out = sys.argv[1], sys.argv[2]
    rows = build(ext)
    write_csv(rows, out)
    import collections
    print(len(rows), collections.Counter(r['record_type'] for r in rows),
          'usable=', sum(r['usable'] for r in rows))
