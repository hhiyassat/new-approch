# -*- coding: utf-8 -*-
"""مسبار بنيوي (الإصدار الرابع، تجريبي): ثلاثة مستويات منفصلة لكل فرضية.

المستوى 1 - المشاهدة المكتوبة: مكوّنات من النص بمواضعها. لا تُعدَّل الخلايا.
المستوى 2 - التوافق البنيوي على الخلايا نفسها داخل الكلمة:
    - سلامة التقطيع للكلمة كاملة (لا للمضيف وحده، ولا يُشترط أن يكون الباقي كلمة مستقلة).
    - تمثيل المضيف داخل الكلمة: تقسيم الخلايا إلى سابقة ومضيف ولاحقة دون فقد أو تكرار.
    - هوية الهمزة في الرأس: الحرف والحركة والدور، تُسجَّل ولا يُستنتج منها همزة وصل.
    - أهلية السابقة والضمير: من مورد معلن، وصحته مرهونة بالتحقق من المرجع.
المستوى 3 - الترخيص النهائي: NOT_AVAILABLE دائمًا في هذه الوحدة.

الحكم: STRUCTURAL_REJECTED أو STRUCTURAL_OPEN. لا يصدر LICENSED، ولا تُحسب OPEN نجاحًا.
كل قاعدة تحمل مستوى ثقتها في RULES؛ القواعد غير الموثّقة تُسجَّل تجريبية.
"""
import copy, json, os
from gate import build_cells, syllabify, MARKCHARS

import hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
RULES_VERSION = 'STRUCTURAL_RULES_5.0'
RESOURCE_FILE = 'data/affixes/attached_pronouns.json'
HAMZA_LETTERS = {'أ', 'إ', 'آ', 'ؤ', 'ئ', 'ء'}
PREFIX_LETTERS = {'ي', 'ت', 'ن', 'أ'}
UNRESOLVED_SEAT = {'إ', 'آ'}                 # الرسم لا يحسم هويتها هنا، فلا تُرفض ولا تُقبل
HA_SINGULAR_FORMS = {'هُ', 'هِ'}
VOWEL_MADD = {'a': 'ا', 'u': 'و', 'i': 'ي'}

RULES = {
    'WHOLE_WORD_SYLLABLES': {'basis': 'مشاهدة بنيوية داخل الكلمة', 'status': 'ACTIVE'},
    'HOST_REPRESENTATION': {'basis': 'تقسيم الخلايا دون فقد أو تكرار', 'status': 'ACTIVE'},
    'PREFIX_LETTER_SET': {'basis': 'قائمة سوابق المضارعة في الرسم، غير موثّقة بمرجع أولي', 'status': 'EXPERIMENTAL'},
    'HAMZA_SEAT': {'basis': 'لا قاعدة موثّقة؛ الهمزة تُسجَّل فقط', 'status': 'UNRESOLVED'},
    'PRONOUN_PARADIGM': {'basis': 'جدول مُجمَّع من مصادر ثانوية، غير موثّق بنص أولي', 'status': 'EXPERIMENTAL'},
    'NO_TANWIN_BEFORE_PRONOUN': {
        'text': 'لا يتصل ضمير متصل بمضيف منوّن في آخره؛ التنوين لا يُكتب قبل الضمير المتصل، فلا يجتمع معه.',
        'scope': 'الأسماء المعربة فقط، مع الضمائر المتصلة الخلوية. لا يشمل الأفعال، ولا يحكم على الأفعال.',
        'evidence': 'قاعدة نحوية عامة في تعليم العربية (كِتَابُهُ، لا *كِتَابٌهُ). لم تُثبت بنص أولي بعد.',
        'accept_example': 'كِتَابُهُ: المضيف كِتَابُ غير منوّن.',
        'reject_example': 'كِتَابٌهُ: المضيف منوّن بالضمة في آخره.',
        'status': 'GENERAL_GRAMMAR_UNVERIFIED',
        'nature': 'شرط اتصال للأسماء، وليس فحص توافق كامل مع الفعل',
    },
    'HA_VOWEL_HARMONY': {
        'text': 'في الهاء المفردة «هُ/هِ»: إذا كان الصوت المباشر قبل الهاء كسرةً أو ياءً ساكنةً فالهاء مكسورة، وإلا فمضمومة. '
                'لا يُتجاوز الصامت الساكن بحثًا عن حركة سابقة، فالنون في «مِنْهُ» تُعامَل بوصفها غير كسرة.',
        'scope': 'الهاء المفردة هُ/هِ فقط. لا تُعمَّم على هُمَا، هُمْ، هُنَّ وصورها المكسورة قبل توثيقها.',
        'evidence': 'قاعدة نحوية عامة في تعليم العربية. لم تُثبت بنص أولي بعد؛ الحالة GENERAL_GRAMMAR_UNVERIFIED.',
        'conflict_policy': 'إن خالف المكتوب القاعدة فالحالة CONFLICT، ولا تُحكم بخطأ النص.',
        'status': 'GENERAL_GRAMMAR_UNVERIFIED',
        'nature': 'فحص جزئي لتوافق حركة الهاء، لا شهادة اتصال كاملة',
    },
}


# ---------------------------------------------------------------- المستوى 1: المشاهدة
def components(word):
    """مكوّنات من النص. لكل موضع نصي أصلٌ واحد (LETTER أو MARK أو MADD...)، والخلية الثانية
    الناتجة عن فكّ الشدة تُمثَّل بمكوّن مشتق DERIVED_LETTER يحمل معرّفًا فريدًا وأصله.
    العلامة بعد الحرف الممدود (مثل سكون الألف في وا) تُربط بالحرف الذي قبلها عبر attached."""
    cells = build_cells(word)
    out, seen = [], set()
    for n, c in enumerate(cells):
        p = c.span[0]
        if p in seen:
            out.append(_comp('DERIVED_LETTER', word[p], p, c.idx, parent=f'LETTER@{p}'))
        else:
            seen.add(p)
            out.append(_comp('LETTER', word[p], p, c.idx))
        for j in range(p + 1, c.span[1]):
            if word[j] in MARKCHARS and j not in seen:
                seen.add(j); out.append(_comp('MARK', word[j], j, c.idx))
        if c.long:
            nxt = cells[n + 1].span[0] if n + 1 < len(cells) else len(word)
            prev_madd, last_extra = False, None
            for j in range(c.span[1], nxt):
                ch = word[j]
                if ch in MARKCHARS:
                    if last_extra is not None and j not in seen:
                        seen.add(j); out.append(_comp('MARK', ch, j, c.idx, attached=last_extra))
                    continue
                if not prev_madd and ch == VOWEL_MADD.get(c.vowel):
                    out.append(_comp('MADD', ch, j, c.idx)); prev_madd = True
                elif prev_madd and ch == 'ا':
                    out.append(_comp('SILENT_ALIF', ch, j, c.idx)); prev_madd = False
                else:
                    out.append(_comp('EXTRA_LETTER', ch, j, c.idx)); prev_madd = False
                last_extra = j
                seen.add(j)
    out.sort(key=lambda x: (x['text_index'], x['id']))
    return out


def _comp(kind, char, text_index, owner, attached=None, parent=None):
    base = f'{kind}@{text_index}'
    cid = base if kind != 'DERIVED_LETTER' else f'{base}#{owner}'
    d = {'id': cid, 'kind': kind, 'char': char, 'text_index': text_index, 'owner_cell': owner}
    if attached is not None:
        d['attached_to'] = attached                # فهرس الحرف المكتوب الذي تعلّقت به العلامة
    if parent is not None:
        d['parent'] = parent
    return d


def _cut_inside_shadda(cells, cut):
    """قطع يقع بين خليتين تنتجان عن الشدة نفسها (مصدر واحد): غير مرخّص."""
    return 0 < cut < len(cells) and cells[cut - 1].span == cells[cut].span


def _ids(cells):
    return tuple(c.identity() for c in cells)


def _whole_legal(word, cells):
    sy, bad = syllabify(copy.deepcopy(cells))
    covered = [i for s in sy for i in s['cells']]
    ok = covered == list(range(len(cells))) and not bad and all(s['valid'] for s in sy)
    return ok, sy


def _boundary(sy, cell_cut):
    starts = {s['cells'][0] for s in sy}
    return 'ALIGNED' if (cell_cut in starts or cell_cut == 0) else 'INSIDE_SYLLABLE'


# ---------------------------------------------------------------- المورد
def _load_paradigm():
    doc = json.load(open(os.path.join(HERE, RESOURCE_FILE), encoding='utf-8'))
    entries = []
    for e in doc['entries']:
        if e['type'] == 'cell':
            cells = build_cells(e['form'])
            entries.append(dict(e, ids=_ids(cells), ncells=len(cells)))
        else:
            entries.append(dict(e, ids=None, ncells=None))
    raw = open(os.path.join(HERE, RESOURCE_FILE), 'rb').read()
    return {'file': RESOURCE_FILE, 'sha256': hashlib.sha256(raw).hexdigest(), 'status': doc['source_status'],
            'complete_within_scope': doc['coverage_declared_complete_within_scope'], 'entries': entries}


PARADIGM = _load_paradigm()


# ---------------------------------------------------------------- الفرضيات
def _result(name, scope, cells, sy, legal, cut_cell, cut_text, comps, range_ids, checks, rejects, rule_ids, extra=None):
    out = {
        'hypothesis': name,
        'scope': scope,
        'observed': {
            'cells': [(c.idx, c.carrier, c.vowel, c.sukun, c.long, sorted(c.flags)) for c in cells],
            'components': comps,
            'range_component_ids': range_ids,
            'cut_text_index': cut_text,
            'syllables': [(s['shape'], list(s['cells'])) for s in sy],
            'cut_vs_syllables': _boundary(sy, cut_cell) if cut_cell is not None else None,
        },
        'structural': {'checks': checks, 'rejections': rejects, 'rules': rule_ids},
        'license': {'status': 'NOT_AVAILABLE', 'reason': 'لا شاهد معجمي أو صرفي في هذه الوحدة'},
        'verdict': 'STRUCTURAL_REJECTED' if rejects else 'STRUCTURAL_OPEN',
    }
    if extra:
        out['structural'].update(extra)
    return out


def _prefix_hypothesis(word):
    cells = build_cells(word)
    legal, sy = _whole_legal(word, cells)
    comps = components(word)
    head = cells[0]
    letter = word[head.span[0]]
    rejects, checks = [], {}
    checks['WHOLE_WORD_SYLLABLES'] = ('DONE', 'FOUND' if legal else 'FAILED')
    if not legal:
        rejects.append('WHOLE_WORD_SYLLABLES')
    if letter in PREFIX_LETTERS or letter in UNRESOLVED_SEAT:
        checks['PREFIX_LETTER_SET'] = ('DONE', 'OK:' + letter)
    else:
        checks['PREFIX_LETTER_SET'] = ('DONE', 'NOT_PREFIX:' + letter)
        rejects.append('PREFIX_LETTER_SET: الحرف ليس من سوابق المضارعة في الرسم')
    if letter in HAMZA_LETTERS:
        checks['HAMZA_SEAT'] = ('DONE', 'UNRESOLVED:' + letter + ':' + str(head.vowel)
                                if letter in UNRESOLVED_SEAT else 'RECORDED:' + letter + ':' + str(head.vowel))
    else:
        checks['HAMZA_SEAT'] = ('DONE', 'NOT_HAMZA')
    checks['PREFIX_VOWEL_OBSERVED'] = ('DONE', 'RECORDED:' + str(head.vowel))
    if len(cells) > 1:
        checks['PREFIX_STEM_JUNCTION'] = ('DONE', 'RECORDED:' + repr(_ids(cells[:2])))
    checks['PATTERN_OF_VERB'] = ('NEEDS_LEXICON', 'وزن الفعل يحتاج شاهدًا معجميًا')
    checks['SUFFIX_CLASS_RIGHT_EDGE'] = ('NOT_IMPLEMENTED', None)
    return _result('PRESENT_PREFIX', 'السابقة في الرأس', cells, sy, legal, 1,
                   _first_text(comps, cells[1].idx) if len(cells) > 1 else None,
                   comps, [c['id'] for c in comps if c['owner_cell'] == head.idx],
                   checks, rejects, ['PREFIX_LETTER_SET', 'HAMZA_SEAT', 'WHOLE_WORD_SYLLABLES'])


def _first_text(comps, owner):
    return next((c['text_index'] for c in comps if c['owner_cell'] == owner), None)


def ha_vowel_rule(cells, ha_idx):
    """فحص توافق حركة الهاء فقط. يقرأ الصوت المباشر قبل الهاء، ولا يتجاوز الصوامت الساكنة.
    يعيد (الحالة، المتوقع، المشاهَد، سياق السابق). الحالة: ACCEPT أو CONFLICT أو NOT_APPLICABLE.
    CONFLICT تعارض بين القاعدة التجريبية والمكتوب، ولا تحكم بخطأ النص."""
    ha = cells[ha_idx]
    if ha.carrier != 'ه' or ha.vowel not in ('u', 'i') or ha_idx == 0:
        return 'NOT_APPLICABLE', None, ha.vowel, None
    prev = cells[ha_idx - 1]                      # الصوت المباشر قبل الهاء، لا أقرب حركة
    prev_id = {'carrier': prev.carrier, 'vowel': prev.vowel, 'long': prev.long, 'sukun': prev.sukun}
    if prev.vowel == 'i' or (prev.carrier == 'ي' and prev.vowel is None and prev.sukun):
        context, expected = 'KASRA_OR_YA_SAKIN', 'i'
    else:
        context, expected = 'OTHER', 'u'          # ومنه: النون الساكنة قبل الهاء تُعامَل بوصفها «غير كسرة»
    state = 'ACCEPT' if ha.vowel == expected else 'CONFLICT'
    return state, expected, ha.vowel, {'prev': prev_id, 'context': context}


def _pronoun_hypotheses(word):
    cells = build_cells(word)
    legal, sy = _whole_legal(word, cells)
    comps = components(word)
    results = []
    for e in PARADIGM['entries']:
        if e['type'] != 'cell' or e['ncells'] >= len(cells):
            continue
        k = e['ncells']
        if _ids(cells[-k:]) != e['ids']:
            continue
        host, suffix = cells[:-k], cells[-k:]
        partition_ok = [c.idx for c in host] + [c.idx for c in suffix] == [c.idx for c in cells]
        tail_owners = {c.idx for c in suffix}
        range_comps = [c for c in comps if c['owner_cell'] in tail_owners]     # كل مكوّنات اللاحقة، بما فيها المدّ
        shadda_cut = _cut_inside_shadda(cells, len(host))
        host_last = cells[len(host) - 1] if host else None
        tanwin_bad = bool(host_last and host_last.tanwin)
        tanwin_check = ('DONE', 'TANWIN_BEFORE_PRONOUN' if tanwin_bad else 'NO_TANWIN_ON_HOST')
        if e['form'] in HA_SINGULAR_FORMS:
            state, expected, got, ctx = ha_vowel_rule(cells, len(host))
            if state == 'NOT_APPLICABLE':
                ha_check = ('NOT_APPLICABLE', 'الهاء ليست ضمة أو كسرة')
            else:
                ha_check = ('DONE', 'FIT:%s:expected=%s:got=%s:prev=%r' % (state, expected, got, ctx['prev']))
        else:
            state, ctx = 'OUT_OF_SCOPE', None
            ha_check = ('NOT_EVALUATED', 'خارج نطاق HA_VOWEL_HARMONY: صيغ الجمع والمثنى لم تُوثَّق بعد')
        checks = {
            'WHOLE_WORD_SYLLABLES': ('DONE', 'FOUND' if legal else 'FAILED'),
            'PARADIGM_ENTRY': ('DONE', 'FOUND:%s:%s' % (e['form'], e['note'])),
            'HA_VOWEL_FIT': ha_check,
            'NO_TANWIN_BEFORE_PRONOUN': tanwin_check,
            'HA_VOWEL_FIT_SCOPE_NOTE': ('DONE', 'فحص جزئي: توافق حركة الهاء فقط، لا صلاحية المضيف ولا الحد الصرفي'),
            'HOST_REPRESENTATION': ('DONE', 'FOUND' if partition_ok else 'FAILED'),
            'HOST_IN_WORD_BOUNDARY': ('DONE', _boundary(sy, len(host))),
            'HOST_STANDALONE_SYLLABLES': ('NOT_REQUIRED', 'الحكم لا يشترط تقطيع المضيف وحده'),
            'CUT_INSIDE_SHADDA': ('DONE', 'CUT_INSIDE' if shadda_cut else 'NOT_INSIDE'),
            'HOST_MORPH_COMPAT': ('NOT_IMPLEMENTED', 'باقي الأصناف: كَ، كُمْ، نَا، نِي، هَا، وغيرها'),
            'PARADIGM_SOURCE': ('NEEDS_SOURCE', PARADIGM['status']),
        }
        rejects = []
        conflicts = [] if state != 'CONFLICT' else [
            'HA_VOWEL_FIT: تعارض بين القاعدة التجريبية والمكتوب؛ لا يُحكم على النص']
        if tanwin_bad:
            rejects.append('NO_TANWIN_BEFORE_PRONOUN: المضيف منوّن في آخره')
        if shadda_cut:
            rejects.append('CUT_INSIDE_SHADDA')
        if not partition_ok:
            rejects.append('HOST_REPRESENTATION')
        if not legal:
            rejects.append('WHOLE_WORD_SYLLABLES')
        results.append(_result('PRONOUN_SUFFIX[%s]' % e['form'], 'لاحقة خلوية من المورد التجريبي',
                               cells, sy, legal, len(host), _first_text(comps, suffix[0].idx), comps,
                               [c['id'] for c in range_comps], checks, rejects,
                               ['WHOLE_WORD_SYLLABLES', 'HOST_REPRESENTATION', 'PARADIGM_ENTRY'],
                               extra={'conflicts': conflicts, 'stem_slice_identities': [c.identity() for c in cells[1:len(cells) - k]],
                                      'suffix_cells': k}))
    if not results:
        checks = {
            'WHOLE_WORD_SYLLABLES': ('DONE', 'FOUND' if legal else 'FAILED'),
            'PARADIGM_ENTRY': ('DONE', 'MISSING_IN_DECLARED_SCOPE'),
            'PARADIGM_SOURCE': ('NEEDS_SOURCE', PARADIGM['status']),
        }
        rejects = ['NO_CELL_PRONOUN_IN_DECLARED_SCOPE']
        results.append(_result('PRONOUN_SUFFIX[none]', 'لا لاحقة خلوية في المورد التجريبي',
                               cells, sy, legal, len(cells) - 1, None, comps, [], checks, rejects,
                               ['PARADIGM_ENTRY']))
    return results


def _waw_hypothesis(word):
    """واو الجماعة: الشرط أن تنتهي الكلمة بمكوّن واو مدّ يليه ألف صامتة، عبر المكوّنات المكتوبة
    (لا بمقارنة فهرس آخر محرف). العلامة بعد الألف الصامتة تُحفظ مع مصدرها دون أثر مفترض."""
    cells = build_cells(word)
    legal, sy = _whole_legal(word, cells)
    comps = components(word)
    base = [c for c in comps if c['kind'] != 'MARK']
    final_marks = [c for c in comps if c['kind'] == 'MARK' and c.get('attached_to') is not None]
    written, range_ids, checks = False, [], {}
    if len(base) >= 2 and base[-1]['kind'] == 'SILENT_ALIF' and base[-2]['kind'] == 'MADD' and base[-2]['char'] == 'و':
        written = True
        tail = [base[-2], base[-1]]
    elif base and base[-1]['kind'] == 'MADD' and base[-1]['char'] == 'و':
        written = True
        tail = [base[-1]]
    else:
        tail = []
    if written:
        tail_ids = {c['text_index'] for c in tail}
        range_ids = [c['id'] for c in tail] + [m['id'] for m in final_marks if m['attached_to'] in tail_ids]
    checks['WHOLE_WORD_SYLLABLES'] = ('DONE', 'FOUND' if legal else 'FAILED')
    checks['WRITTEN_WAW_MADD_AT_END'] = ('DONE', 'FOUND' if written else 'MISSING_EVIDENCE')
    trailing = [m for m in final_marks if written and m['attached_to'] == tail[-1]['text_index']] if tail else []
    checks['FINAL_MARK_ON_SILENT_ALIF'] = ('DONE', 'RECORDED:%s:source=%s:effect=NO_EFFECT_ASSIGNED' % (
        trailing[0]['char'], trailing[0]['parent'] if 'parent' in trailing[0] else 'MARK@%d' % trailing[0]['text_index'])
        if trailing else 'NONE')
    checks['JUNCTION_VOWEL_OBSERVED'] = ('DONE', 'UNASSIGNED:' + str(cells[-1].vowel))
    checks['JUNCTION_VOWEL_OWNER'] = ('NOT_IMPLEMENTED', None)
    rejects = [] if written else ['WRITTEN_WAW_MADD_AT_END: لا واو مدّ مكتوبة في نهاية الكلمة']
    if written and not legal:
        rejects.append('WHOLE_WORD_SYLLABLES')
    return _result('WAW_ALIF_SUFFIX', 'نطاق مكوّن المدّ والألف الصامتة في النهاية', cells, sy, legal,
                   None, tail[0]['text_index'] if tail else None, comps, range_ids, checks, rejects,
                   ['WHOLE_WORD_SYLLABLES', 'WRITTEN_WAW_MADD_AT_END'])


def probe(word):
    return _pronoun_hypotheses(word) + [_prefix_hypothesis(word), _waw_hypothesis(word)]


def _sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()


def certificate(word):
    cells = build_cells(word)
    legal, sy = _whole_legal(word, cells)
    return {
        'word': word,
        'rules_version': RULES_VERSION,
        'rules_sha256': _sha(RULES),
        'resource_file': PARADIGM['file'],
        'resource_sha256': PARADIGM['sha256'],
        'components': components(word),
        'cells': [(c.idx, c.carrier, c.vowel, c.sukun, c.long) for c in cells],
        'syllables': [(s['shape'], list(s['cells'])) for s in sy],
        'rules': RULES,
        'hypotheses': probe(word),
        'resource': {'file': PARADIGM['file'], 'source_status': PARADIGM['status']},
        'trial': True,
    }


_CODES = {'rules': 'RULES_MISMATCH', 'rules_sha256': 'RULES_HASH_MISMATCH', 'rules_version': 'RULES_VERSION_MISMATCH',
          'resource_sha256': 'RESOURCE_HASH_MISMATCH', 'resource_file': 'RESOURCE_FILE_MISMATCH',
          'components': 'COMPONENTS_MISMATCH', 'cells': 'CELLS_MISMATCH', 'syllables': 'SYLLABLES_MISMATCH',
          'hypotheses': 'HYPOTHESES_MISMATCH', 'resource': 'RESOURCE_META_MISMATCH', 'word': 'WORD_MISMATCH'}


def verify(cert, word):
    """التحقق يقارن الشهادة كلها بإعادة حساب مقيَّدة بالكلمة المسجَّلة، وبإصدار القواعد وبصمتها،
    وبالمورد وبصمته. إعادة الحساب وحدها لا تكفي: أي تغيير في أي حقل يظهر كخطأ."""
    errors = []
    if cert.get('word') != word:
        errors.append('WORD_MISMATCH')
    ids = [c['id'] for c in cert.get('components', [])]
    if len(ids) != len(set(ids)):
        errors.append('DUPLICATE_COMPONENT')
    fresh = json.loads(json.dumps(certificate(word)))
    for key in sorted(set(fresh) | set(cert)):
        if key not in fresh:
            errors.append('UNKNOWN_KEY:' + key)
        elif cert.get(key) != fresh[key]:
            errors.append(_CODES.get(key, key.upper() + '_MISMATCH'))
    for c in cert.get('components', []):
        if not (0 <= c['text_index'] < len(word)) or word[c['text_index']] != c['char']:
            errors.append('SOURCE_CHAR_MISMATCH:' + c['id'])
    return sorted(set(errors))


if __name__ == '__main__':
    import sys
    words = sys.argv[1:] or ['نَكْتُبُ', 'نَكْتُبُهُ', 'كَفَرُوا', 'رَيْبَ']
    print(json.dumps([certificate(w) for w in words], ensure_ascii=False, indent=2))
