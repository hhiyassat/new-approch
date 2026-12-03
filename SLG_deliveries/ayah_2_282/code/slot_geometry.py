# -*- coding: utf-8 -*-
"""هندسة الخانات على مستوى الجملة (docs/حدود_التقطيع.md §٣-٦، §٨، §١٩).

ما يفعله هذا الملف:
- كل ملء لخانة، وكل فتح لخانة، وكل بقاء خانة مفتوحة = انتقال مسجّل له: قاعدة، وشرط، ومصدر (فهرس الكلمة وخلاياها)، وحكم.
- الخانة لها سعة (أي صنف يقبل الحشوة) وحالة إشغال. لا تُملأ خانة مشغولة، ولا تُفتح خانة بلا قاعدة.
- الجملة تشبع فقط إذا لم تبق خانة مفتوحة. حرف الجر يفتح خانة مجرور تُملأ باسم، ولا تُغلق الجملة قبلها.
- الكلمة التي لا يُحسم صنفها (مؤجل) لا تملأ خانة؛ الخانة تبقى مفتوحة مع سبب PENDING.
- حدود الجمل: علامات الترقيم (. ؟ !) وفقرة جديدة بسطر جديد. لا تُبدأ جملة جديدة من كلمة لا تجد موضعًا إلا بحد مرخص.
- التقطيع المقطعي: كل مقطع يجب أن يكون في Σ = {CV, CVV, CVC, CVVC, CVCC, CVVCC}، والمقطع ذو القفلين لا يقع إلا أخيرًا.

ما لا يفعله: لا يحسم الصنف من غير الجدول المرخص، ولا يخترع أدوارًا نحوية.
"""
import copy, re, unicodedata
import gate
import word_class as W

SIGMA = {'CV', 'CVV', 'CVC', 'CVVC', 'CVCC', 'CVVCC'}
SENT_END = {'.', '؟', '!', '؛'}
# علامات الوقف القرآنية: حدود جملة قرينة لا شهادة؛ تُحفظ في النص ولا تدخل الكلمة
STOP_MARKS = {'\u06D6', '\u06D7', '\u06D8', '\u06D9', '\u06DA', '\u06DB', '\u06DC', '\u06DD'}
DOUBLE_CODA = {'CVCC', 'CVVCC'}


def _split_words(text):
    """يرجع قائمة (كلمة، فهرس_الفقرة، فهرس_الجملة). الجملة تنتهي بعلامة ترقيم أو بسطر جديد."""
    tokens = []
    for p_idx, para in enumerate([p for p in text.split('\n') if p.strip()]):
        s_idx = 0
        for tok in para.split():
            ends_set = SENT_END | STOP_MARKS
            core = tok.rstrip(''.join(ends_set))
            ends = tok[len(core):]
            if core:
                tokens.append({'word': core, 'para': p_idx, 'sent': s_idx})
            if any(ch in ends_set for ch in ends):
                s_idx += 1
    return tokens


def shape_check(word):
    """يعيد (ok, سبب, أشكال المقاطع). لا يقبل كلمة يتعذر بناؤها أو فيها مقطع خارج Σ أو قفل مزدوج غير أخير."""
    try:
        cells = gate.build_cells(word)
    except ValueError as e:
        return False, 'UNSUPPORTED_GLYPH: ' + str(e), []
    syl, residue = gate.syllabify(copy.deepcopy(cells))
    shapes = [s['shape'] for s in syl]
    if residue:
        return False, 'RESIDUE_NOT_SYLLABIFIED', shapes
    if not shapes:
        return False, 'NO_SYLLABLE', shapes
    bad = [s for s in shapes if s not in SIGMA]
    if bad:
        return False, 'SHAPE_OUTSIDE_SIGMA: ' + ','.join(bad), shapes
    if any(s in DOUBLE_CODA for s in shapes[:-1]):
        return False, 'DOUBLE_CODA_NOT_FINAL', shapes
    return True, 'OK', shapes


def classify(word):
    c = W.classify(word)
    return c['class'], c['evidence']


# قواعد فتح الخانات وملئها (كل قاعدة لها معرّف يظهر في السجل)
R_PREP_OPENS_GENITIVE = 'R_PREP_OPENS_GENITIVE'   # حرف الجر يفتح خانة مجرور تقبل اسمًا
R_NOMINAL_OPENS_KHABAR = 'R_NOMINAL_OPENS_KHABAR'  # مبتدأ اسمي معرّف يفتح خانة خبر
R_FILL_NOUN = 'R_FILL_NOUN'                       # الاسم المحسوم يملأ خانة تقبل اسمًا
R_FILL_PP = 'R_FILL_PP'                           # شبه الجملة (حرف جر + اسم) يملأ خانة الخبر


class Sentence:
    def __init__(self, para, idx):
        self.para, self.idx = para, idx
        self.units = []          # {'word','class','evidence','shapes','shape_ok'}
        self.slots = []          # {'id','kind','accepts','occupant','open_by'}
        self.transitions = []    # {'rule','from','to','cause','verdict','reason'}
        self.pending = []
        self.status = 'EMPTY'

    def _log(self, rule, frm, to, cause, verdict, reason=''):
        self.transitions.append({'rule': rule, 'from': frm, 'to': to, 'cause': cause,
                                 'verdict': verdict, 'reason': reason})

    def _open_slot(self, kind, accepts, rule, cause):
        slot = {'id': 'S%d' % (len(self.slots) + 1), 'kind': kind, 'accepts': accepts,
                'occupant': None, 'open_by': cause}
        self.slots.append(slot)
        self._log(rule, 'NONE', 'OPEN:' + slot['id'], cause, 'STEP_ACCEPTED_NOT_LICENSED', kind)
        return slot

    def _open(self):
        return [s for s in self.slots if s['occupant'] is None]

    def feed(self, unit_index, word):
        ok, why, shapes = shape_check(word)
        cls, ev = classify(word)
        unit = {'word': word, 'class': cls, 'evidence': ev, 'shapes': shapes, 'shape_ok': ok,
                'shape_reason': why, 'index': unit_index}
        self.units.append(unit)
        cause = 'unit#%d:%s' % (unit_index, word)
        if not ok:
            self.pending.append({'unit': unit_index, 'reason': why})
            self._log('SHAPE_GATE', 'OPEN', 'PENDING', cause, 'PENDING', why)
            return
        # 1) هل توجد خانة مفتوحة تقبل الكلمة؟
        if cls == 'مؤجل':
            if self._open():
                self.pending.append({'unit': unit_index, 'reason': 'CLASS_UNDETERMINED'})
                self._log('CLASS_GATE', 'OPEN', 'PENDING', cause, 'PENDING', 'الصنف غير محسوم؛ لا تملأ خانة')
            else:
                self.pending.append({'unit': unit_index, 'reason': 'CLASS_UNDETERMINED_NO_SLOT'})
                self._log('CLASS_GATE', 'NONE', 'PENDING', cause, 'PENDING', 'لا خانة مفتوحة والصنف غير محسوم')
            return
        # الخانة الأحدث (الأعمق) تُملأ أولًا: المجرور يملأ قبل الخبر الذي ينتظر شبه الجملة
        target = next((s for s in reversed(self._open()) if cls in s['accepts']), None)
        if target is not None:
            target['occupant'] = unit_index
            self._log(R_FILL_NOUN if cls == 'اسم' else R_FILL_PP, target['id'] + ':OPEN',
                      target['id'] + ':FILLED', cause, 'STEP_ACCEPTED_NOT_LICENSED', 'ملء ' + target['kind'])
        elif cls == 'حرف' and ev.startswith('LEXICON:حرف جر'):
            self._open_slot('GENITIVE', ['اسم'], R_PREP_OPENS_GENITIVE, cause)
            return
        elif cls == 'اسم' and not self.units[:-1] and ev == 'ARTICLE':
            self._open_slot('KHABAR', ['اسم'], R_NOMINAL_OPENS_KHABAR, cause)
            return
        else:
            self.pending.append({'unit': unit_index, 'reason': 'NO_LICENSED_SLOT'})
            self._log('SLOT_FIT', 'OPEN', 'PENDING', cause, 'PENDING',
                      'لا خانة مفتوحة تقبل هذه الكلمة بقاعدة مرخصة')
            return
        # 2) إذا امتلأ مجرور تحت خانة الخبر (شبه الجملة) فنقل الحشوة
        if target and target['kind'] == 'GENITIVE':
            host = next((s for s in self.slots if s['kind'] == 'KHABAR' and s['occupant'] is None), None)
            if host is not None:
                host['occupant'] = ('PP', target['id'])
                self._log(R_FILL_PP, host['id'] + ':OPEN', host['id'] + ':FILLED',
                          cause, 'STEP_ACCEPTED_NOT_LICENSED', 'شبه الجملة تملأ الخبر')

    def finish(self):
        open_slots = self._open()
        if not self.units:
            self.status = 'EMPTY'
        elif open_slots or self.pending:
            self.status = 'OPEN_PENDING'
        else:
            self.status = 'SATURATED'
        return self.status


def read_text(text):
    """يرجع الفقرات وجملها مع السجل الكامل. الجملة تُغلق عند علامة الترقيم أو نهاية النص."""
    toks = _split_words(text)
    paras = {}
    sentences = []
    cur = None
    k = 0
    for t in toks:
        if cur is None or cur.idx != (t['para'], t['sent']):
            if cur is not None:
                cur.finish()
                sentences.append(cur)
            cur = Sentence(t['para'], (t['para'], t['sent']))
        cur.feed(k, t['word'])
        k += 1
    if cur is not None:
        cur.finish()
        sentences.append(cur)
    for s in sentences:
        paras.setdefault(s.para, []).append(s)
    return paras
