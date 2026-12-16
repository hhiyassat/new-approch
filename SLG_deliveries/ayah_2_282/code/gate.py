# -*- coding: utf-8 -*-
"""
بوابة العوامل والمبنيات (SLG/NABT) على النص المكتوب:
  الخلايا المكتوبة → المقاطع المرخّصة → تركيب المقاطع وحدّها → الوجوه → شاهد التعيين → الحكم.

المصدر الوحيد لكل شيء في هذه الوحدة:
  - تعريف الخلية وترقيمها:         CARRIERS, MARK_INDEX, atom()
  - أشكال المقاطع وقواعد الحد:      SIX, FINAL_ONLY, syllabify()
  - المرشحون والشواهد:              LEXICON (بذرة من قائمة الاختبارات، غير مستنفدة)
  - القرار:                         decide()

المدخل النص المكتوب كما هو. لا تُسقط همزة وصل ولا لام، ولا تُضاف حركة غير مكتوبة
دون وسمها UNMARKED. النطق المشتق في normalize() لا يدخل هنا.
"""
from dataclasses import dataclass, field

# ---------------------------------------------------------------- الخلايا
CARRIERS = 'ءبتثجحخدذرزسشصضطظعغفقكلمنهوية'      # 29 حاملاً (الألف حرف مدّ لا حامل)
assert len(CARRIERS) == 29
FATHA, DAMMA, KASRA, SUKUN = 'َ', 'ُ', 'ِ', 'ْ'
MARK_INDEX = {FATHA: 0, DAMMA: 1, KASRA: 2, SUKUN: 3}   # الحالات الأربع
VOWEL_OF = {FATHA: 'a', DAMMA: 'u', KASRA: 'i'}
TANWIN_OF = {'\u064B': 'a', '\u064C': 'u', '\u064D': 'i'}
TANWIN_OF.update({'\u08F0': 'a', '\u08F1': 'u', '\u08F2': 'i'})   # التنوين المفتوح في المصحف
WAQF = set('\u06D6\u06D7\u06D8\u06DA\u06DB\u06DC\u06E2')       # علامات الوقف: لا صوت لها، تُوسم
SMALL_MADD = {'\u06E5', '\u06E6'}                                  # واو/ياء صغيرة: علامات مدّ
ALIF_MAQ = '\u0649'                                                  # ى المقصورة
MADDA_MARK, HAMZA_ABOVE, HAMZA_BELOW = '\u0653', '\u0654', '\u0655'
TATWEEL = '\u0640'
NON_PHONETIC = {'\u200f', '\u06de', '\u06e9', '\u06ed', '\u06e4', '\u06e7', '\u06e8', '\u06ec'}   # محرف اتجاه، ۞، ۩، ميم سفلية، مدّة صغيرة
SHADDA, DAGGER, SMALL_SUKUN = 'ّ', 'ٰ', 'ۡ'
MARKCHARS = set(MARK_INDEX) | set(TANWIN_OF) | {SHADDA, DAGGER, SMALL_SUKUN, MADDA_MARK, HAMZA_ABOVE, HAMZA_BELOW}
SILENT_CARRIER = '\u06e0'                 # مستطيل صغير عمودي: الحامل لا يُنطق فيُهمل
MARKCHARS |= WAQF | SMALL_MADD | {SILENT_CARRIER} | {'\u06e7', '\u06e8', '\u06ec', '\u06e4'}
ALIF = 'ا'
WASLA = 'ٱ'
HAMZA_ALIF = {'أ': 'ء', 'إ': 'ء', 'آ': 'ء'}
MADD_OF = {'و': 'u', 'ي': 'i'}                              # حرف المدّ بعد الحركة المطابقة


def _prev_base(word, i):
    """الحرف الأساسي السابق للموضع i (تجاهل العلامات)، أو سلسلة فارغة."""
    k = i - 1
    while k >= 0 and word[k] in MARKCHARS:
        k -= 1
    return word[k] if k >= 0 else ''


def atom(carrier, state):
    """منظومة 116: 4·c + m، حيث c فهرس الحامل وm حالة الحركة."""
    return 4 * CARRIERS.index(carrier) + state


@dataclass
class Cell:
    idx: int
    carrier: str
    vowel: str = None           # a / u / i أو None
    sukun: bool = False
    long: int = 0               # 2 إذا كان معها مدّ مكتوب
    shadda: str = None          # 'first' / 'second' إذا نتجت عن فكّ شدة
    tanwin: bool = False
    span: tuple = (0, 0)        # موضع الحرف في النص الأصلي
    flags: list = field(default_factory=list)

    @property
    def atom(self):
        if self.vowel:
            return atom(self.carrier, MARK_INDEX[{'a': FATHA, 'u': DAMMA, 'i': KASRA}[self.vowel]])
        return atom(self.carrier, MARK_INDEX[SUKUN])

    def identity(self):
        return (self.carrier, self.vowel, self.sukun, self.long)


def build_cells(word):
    """النص المكتوب → خلايا. يرفع خطأ على أي رمز غير معروف (لا تخمين)."""
    cells, i, n = [], 0, len(word)
    elided = _solar_elision(word)
    while i < n:
        if elided and elided[0] <= i < elided[1]:
            i = elided[1]
            continue
        ch = word[i]
        if ch in NON_PHONETIC:
            if cells:
                cells[-1].flags.append('NON_PHONETIC:' + format(ord(ch), 'x'))
            i += 1
            continue
        if ch == TATWEEL:
            marks, j = _marks_after(word, i + 1)
            if any(m in (HAMZA_ABOVE, HAMZA_BELOW) for m in marks):
                c = _cell_from_marks(len(cells), 'ء', marks, (i, j))
                c.flags.append('TATWEEL_HAMZA_SEAT')
                cells.append(c)
            elif cells:
                cells[-1].flags.append('TATWEEL')
            i = j
            continue
        if ch in WAQF or ch in SMALL_MADD or ch == MADDA_MARK:
            if cells:
                cells[-1].flags.append('WAQF' if ch in WAQF else 'SMALL_MADD_MARK' if ch in SMALL_MADD else 'MADDA_MARK')
            i += 1
            continue
        if ch == ALIF_MAQ:
            # ى مقصورة: مدّ بعد الفتحة أو المنوّنة بالفتح، أو ياء مدّ بعد الكسرة
            if cells and cells[-1].vowel in ('a', 'i') and not cells[-1].long:
                cells[-1].long = 2
                cells[-1].flags.append('MADD_ALIF_MAQSURA')
                i += 2 if i + 1 < n and word[i + 1] == DAGGER else 1   # ىٰ: الخنجرية جزء منها
                continue
            raise ValueError(f'ى بلا حامل مدّ عند الموضع {i} في {word!r}')
        if ch == ALIF and _marks_after(word, i + 1)[0] and any(m in (HAMZA_ABOVE, HAMZA_BELOW) for m in _marks_after(word, i + 1)[0]):
            marks, j = _marks_after(word, i + 1)
            c = _cell_from_marks(len(cells), 'ء', marks, (i, j))
            c.flags.append('HAMZA_ON_ALIF')
            if MADDA_MARK in marks:
                c.vowel, c.sukun, c.long = 'a', False, 2       # أٓ = ʔā: المدّة تعني فتحة طويلة
                c.flags = [f for f in c.flags if f != 'UNMARKED'] + ['MADDA_AS_LONG_A']
            cells.append(c)
            i = j
            continue
        if ch in MADD_OF and i + 1 <= n:
            # واو/ياء بلا حركة بعد الحركة المطابقة = مدّ
            nxt_marks, after = _marks_after(word, i + 1)
            # واو الجماعة المدّية قبل الألف الصامتة (ءَامَنُوٓاْ): المدّة (ٓ) فوق الواو لا تجعلها حاملًا
            madda_before_silent_alif = (nxt_marks == [MADDA_MARK] and after < n and word[after] == ALIF
                                        and ch == 'و' and cells and cells[-1].vowel == 'u' and not cells[-1].long)
            if (not nxt_marks or madda_before_silent_alif) and cells and cells[-1].vowel == MADD_OF[ch] and not cells[-1].long:
                cells[-1].long = 2
                cells[-1].flags.append('MADD_' + ch)
                i = after if madda_before_silent_alif else i + 1
                continue
        if ch == ALIF or ch == DAGGER:
            prev_base = next((word[k] for k in range(i - 1, -1, -1) if word[k] not in MARKCHARS), '')
            if ch == ALIF and prev_base == 'و' and _marks_after(word, i + 1)[1] == n:
                # ألف واو الجماعة في آخر الكلمة (كَفَرُواْ): صامتة
                if cells:
                    cells[-1].flags.append('SILENT_ALIF_WAW_PLURAL')
                i = _marks_after(word, i + 1)[1]      # الألف مع سكونها أو خنجريتها
                continue
            if ch == ALIF and cells and cells[-1].tanwin and cells[-1].vowel == 'a' and not cells[-1].long:
                # ألف الرسم بعد تنوين الفتح (رَغَدًا): ليست مدًّا (G05)، ولا حاملًا، ولا تُقرأ حركةً.
                # تبقى في سجل المصدر: تُضم إلى امتداد خلية التنوين فيبقى النص مستعادًا حرفيًّا.
                j = _marks_after(word, i + 1)[1]
                cells[-1].flags.append('ORTHOGRAPHIC_ALIF_AFTER_TANWIN')
                cells[-1].span = (cells[-1].span[0], j)
                i = j
                continue
            if cells and cells[-1].vowel == 'a' and not cells[-1].long:
                cells[-1].long = 2
                cells[-1].flags.append('MADD_ALIF')
                i = _marks_after(word, i + 1)[1] if ch == ALIF else i + 1
                continue
            if not cells and ch == ALIF:
                marks, j = _marks_after(word, i + 1)
                if marks:
                    # ألف في أول الكلمة عليها حركة مكتوبة (اِضْرِبْ): الحركة مكتوبة لا مستنتجة
                    c = _cell_from_marks(0, 'ء', marks, (i, j))
                    c.flags.append('ALIF_INITIAL')
                    cells.append(c)
                    i = j
                    continue
                # ألف مكتوبة في أول الكلمة بلا حركة مكتوبة (ال، ا...): خلية صامتة الحركة.
                # عقد المكتوب فقط: لا تُستنتج فتحة ولا كسرة. الخلية تبقى في السجل، ولا تُعدّ نواةً،
                # والتحقيق الصوتي معلّق (pending).
                c = Cell(0, 'ء', vowel=None, span=(i, i + 1))
                c.flags += ['ALIF_INITIAL', 'INITIAL_VOWEL_UNWRITTEN']
                cells.append(c)
                i += 1
                continue
            if cells and not _marks_after(word, i + 1)[0]:
                # ألف مكتوبة وسط الكلمة بلا حركة، وبعد حركة لا يوجد لها فرع مدّ أو صمت (بِالرَّجُلِ: ألف «ال»
                # بعد كسرة البادئة): خلية صامتة الحركة ومعلّقة. لا تُدخل حركة، ولا تُعطى صامتًا في التقطيع.
                c = Cell(len(cells), 'ء', vowel=None, span=(i, i + 1))
                c.flags += ['ALIF_MIDWORD_UNCARRIED', 'WASLA_MIDWORD_SILENT']
                cells.append(c)
                i += 1
                continue
            raise ValueError(f'ألف بلا حامل عند الموضع {i} في {word!r}')
        if ch == 'آ' and cells and cells[-1].vowel == 'a' and not cells[-1].long:
            # آ المركّبة (NFC) بعد فتحة = ا+ٓ بعد فتحة: مدّ على الحرف السابق، لا حامل جديد
            cells[-1].long = 2
            cells[-1].flags.append('NFC_COMPOSED_MADDA_ALIF')
            i += 1
            continue
        if ch == WASLA or ch in HAMZA_ALIF:
            carrier = 'ء'
            marks, j = _marks_after(word, i + 1)
            c = _cell_from_marks(len(cells), carrier, marks, (i, j))
            c.flags.append('WASLA' if ch == WASLA else 'HAMZA_ON_ALIF')
            if ch == WASLA and cells:
                # همزة الوصل في وسط الكلمة صامتة: الخلية تبقى (للتقشير ومطابقة السجل)، ولا تُعطي صامتًا في التقطيع
                c.flags.append('WASLA_MIDWORD_SILENT')
            if ch == WASLA and not cells and not marks:
                # همزة الوصل في أول الكلمة بلا حركة مكتوبة: لا تُستنتج حركتها (عقد المكتوب فقط).
                # الخلية صامتة الحركة ومعلّقة؛ لا تُعدّ نواةً في التقطيع
                c.vowel = None
                c.sukun = False
                c.flags = [f for f in c.flags if f != 'UNMARKED'] + ['INITIAL_VOWEL_UNWRITTEN']
            if ch == 'آ' or MADDA_MARK in marks:
                c.vowel, c.sukun, c.long = 'a', False, 2
                c.flags = [f for f in c.flags if f != 'UNMARKED'] + ['MADDA_AS_LONG_A']
            cells.append(c)
            i = j
            continue
        if ch in CARRIERS:
            marks, j = _marks_after(word, i + 1)
            if SILENT_CARRIER in marks:
                if cells:
                    cells[-1].flags.append('SILENT_CARRIER_DROPPED')
                i = j
                continue
            if SHADDA in marks and not cells:
                # شدة أول الكلمة: أدائية (مالك)، لا تُنشئ حاملًا ساكنًا قبل الحرف.
                # تُكتب الحركة المكتوبة فقط، وتُوسم الشدة. (شدة الحرف الشمسي بعد «ال» لم تُغيَّر بعد:
                # مرتبطة بترخيص ART-WRITTEN في peel وتحتاج إعادة تصميم في الدفعة التالية.)
                rest = [m for m in marks if m != SHADDA]
                c = _cell_from_marks(len(cells), ch, rest, (i, j))
                c.flags.append('INITIAL_SHADDA_PERFORMATIVE')
                if c.vowel is None:
                    # بلا حركة مكتوبة: لا يُفترض سكون ولا حركة، فلا يُنشأ حامل ساكن
                    c.sukun = False
                    c.flags = [f for f in c.flags if f != 'UNMARKED'] + ['NO_VOWEL_MARK']
                cells.append(c)
            elif SHADDA in marks and ch in 'تد' and _prev_base(word, i) in ('ت', 'د') and _prev_base(word, i) != ch:
                # شدة على ت/د بعد د/ت: علامة إدغام المتماثلين (د ت)، تُحذف بلا أثر في الخلايا.
                # لا فكّ ولا قراءة صرفية؛ تبقى في سجل المصدر (الهوية = الحرف بحركته فقط).
                c = _cell_from_marks(len(cells), ch, [m for m in marks if m != SHADDA], (i, j))
                c.flags.append('IDGHAM_SHADDA_NO_EFFECT')
                cells.append(c)
            elif SHADDA in marks:
                first = Cell(len(cells), ch, sukun=True, shadda='first', span=(i, j))
                rest = [m for m in marks if m != SHADDA]
                second = _cell_from_marks(len(cells) + 1, ch, rest, (i, j))
                second.shadda = 'second'
                second.flags.append('SHADDA_SPLIT')
                cells += [first, second]
            else:
                cells.append(_cell_from_marks(len(cells), ch, marks, (i, j)))
            i = j
            continue
        if ch in ('\u0626', '\u0624'):            # ئ ؤ المركّبتان: الهمزة على الكرسي (ء صامت)
            marks, j = _marks_after(word, i + 1)
            c = _cell_from_marks(len(cells), 'ء', marks, (i, j))
            c.flags.append('HAMZA_SEAT_COMPOSED')
            cells.append(c)
            i = j
            continue
        raise ValueError(f'رمز غير مدعوم {ch!r} عند {i} في {word!r}')
    if elided and cells:
        cells[0].flags.append('SOLAR_LAM_ELIDED')
    for c in cells:
        if c.carrier == 'ء' and c.vowel is None and not c.sukun:
            c.flags.append('UNMARKED')
    return cells


SOLAR = set('تثدذرزسشصضطظلن')
RELATIVE = {'الذي', 'الذين', 'التي', 'اللذان', 'اللذين', 'اللتان', 'اللتين',
            'اللاتي', 'اللواتي', 'اللائي', 'الذا', 'الذى'}


def _is_relative(word):
    skel = ''.join(c for c in word if c not in MARKCHARS and c != '\u0640')
    return skel.replace('ٱ', 'ا') in RELATIVE


def _solar_elision(word):
    """ال قبل حرف شمسي: تُحذف اللام، ويُوسم ذلك استنتاجاً. الاسم الموصول مستثنى."""
    if len(word) > 1 and word[0] in (WASLA, ALIF) and word[1] == 'ل' and not _is_relative(word):
        j = 2
        while j < len(word) and word[j] in MARKCHARS:
            j += 1
        if j < len(word) and word[j] in SOLAR:
            return (1, j)
    return None


def _marks_after(word, j):
    marks = []
    while j < len(word) and word[j] in MARKCHARS:
        marks.append(word[j])
        j += 1
    return marks, j


def _cell_from_marks(idx, carrier, marks, span):
    # الهمزة المكتوبة على نبرة (ي/و + ٔ): الصامت ء على الكرسي، والكرسي لا صامت له
    seat_hamza = carrier in ('ي', 'و') and HAMZA_ABOVE in marks
    if seat_hamza:
        carrier = 'ء'
    c = Cell(idx, carrier, span=span)
    if seat_hamza:
        c.flags.append('HAMZA_SEAT_' + ('YA' if carrier == 'ء' and span and False else 'SEAT'))
    for m in marks:
        if m in TANWIN_OF:
            c.vowel = TANWIN_OF[m]
            c.tanwin = True
        elif m in VOWEL_OF_MARKS:
            c.vowel = VOWEL_OF_MARKS[m]
        elif m in (SUKUN, SMALL_SUKUN):
            c.sukun = True
    if DAGGER in marks:
        # الخنجرية U+0670: بعد فتحة هي ألف المدّ (ذَٰلِكَ = ذالِكَ)، وغير ذلك لا تُقرأ وتُوسم
        if c.vowel == 'a' and not c.long:
            c.long = 2
            c.flags.append('DAGGER_MADD_ALIF')
        else:
            c.flags.append('DAGGER_NOT_READ')
    if c.vowel is None and not c.sukun:
        c.sukun = True
        c.flags.append('UNMARKED')          # حركة غير مكتوبة: تُوسم استنتاجاً
    return c


VOWEL_OF_MARKS = {FATHA: 'a', DAMMA: 'u', KASRA: 'i'}

# ---------------------------------------------------------------- المقاطع
SIX = ('CV', 'CVV', 'CVC', 'CVVC', 'CVCC', 'CVVCC')
FINAL_ONLY = ('CVCC', 'CVVCC')


# خلايا بلا حركة مكتوبة لا تدخل التقطيع (عقد المكتوب فقط): تبقى في السجل ومعلّقة
UNWRITTEN_SILENT_FLAGS = ('WASLA_MIDWORD_SILENT', 'INITIAL_VOWEL_UNWRITTEN', 'ALIF_MIDWORD_UNCARRIED')


import itertools as _it
import copy as _copy

UNKNOWN_VOWEL_CHOICES = (None, 'a', 'i', 'u')   # None = غير محقَّقة (صامتة)، والبقية احتمالات الحركة


def unwritten_outcomes(cells, fn):
    """يطبّق fn على كل احتمال للخلايا غير مكتوبة الحركة، ويعيد مجموعة النتائج.
    لا يُختار تأويل: العلاقة تُعدّ مثبتة إن كانت نتيجتها واحدة في كل الاحتمالات، وإلا تُعلّق."""
    pos = [i for i, c in enumerate(cells) if c.vowel is None and any(f in c.flags for f in UNWRITTEN_SILENT_FLAGS)]
    if not pos:
        return {fn(cells)}
    outs = set()
    for combo in _it.product(UNKNOWN_VOWEL_CHOICES, repeat=len(pos)):
        cp = _copy.deepcopy(cells)
        for i, v in zip(pos, combo):
            if v is not None:
                c = cp[i]
                c.vowel, c.sukun = v, False
                c.flags = [f for f in c.flags if f not in UNWRITTEN_SILENT_FLAGS] + ['HYPOTHETICAL_VOWEL']
        outs.add(fn(cp))
    return outs


def _tokens(cells):
    toks = []
    for c in cells:
        if any(f in c.flags for f in UNWRITTEN_SILENT_FLAGS):
            if c.vowel:
                toks.append(('V', c.idx, c))
            continue
        if c.vowel:
            toks.append(('C', c.idx, c))
            toks.append(('VV' if c.long else 'V', c.idx, c))
        else:
            toks.append(('C', c.idx, c))
    return toks


def syllabify(cells):
    """→ (المقاطع, البقايا). كل مقطع: شكله وخلاياه ومجاله وحدّه وسبب قبوله."""
    toks = _tokens(cells)
    sy, residue = [], []
    i, n = 0, len(toks)
    while i < n:
        t = toks[i]
        if t[0] != 'C' or i + 1 >= n or toks[i + 1][0] not in ('V', 'VV'):
            if t[0] == 'C' and sy:
                sy[-1]['coda'].append(t[1]); i += 1; continue
            residue.append(t); i += 1; continue
        nuc = toks[i + 1]
        cur = {'onset': t[1], 'nuc': nuc[0], 'coda': []}
        j, cons = i + 2, []
        while j < n and toks[j][0] == 'C':
            cons.append(toks[j][1]); j += 1
        if j < n and toks[j][0] in ('V', 'VV'):
            cur['coda'] = cons[:-1]; nxt = j - 1
        else:
            cur['coda'] = cons; nxt = j
        sy.append(cur); i = nxt
    out = []
    for k, s in enumerate(sy):
        cell_ids = [s['onset']] + [x for x in s['coda']]
        # الصامت المدغم (ل+لّ في وَلْلَهُ): نصف الشدة بعد الصامت نفسه يُحسب مرة واحدة لا قفلين
        real_coda = []
        for x in s['coda']:
            if real_coda and cells[x].shadda == 'first' and cells[real_coda[-1]].carrier == cells[x].carrier:
                continue
            real_coda.append(x)
        shape = 'C' + ('VV' if s['nuc'] == 'VV' else 'V') + 'C' * len(real_coda)
        last = k == len(sy) - 1
        nxt_onset = sy[k + 1]['onset'] if not last else None
        # الاستثناء: نصف الشدة المكتوبة وحده قفل، بعده الصامت التالي نفسه؛ لا قفل قبله
        geminate = (len(s['coda']) == 1 and nxt_onset is not None
                    and cells[nxt_onset].carrier == cells[s['coda'][-1]].carrier)
        ok_shape = shape in SIX
        ok_final = last or shape not in FINAL_ONLY or geminate
        span = (cells[cell_ids[0]].span[0], cells[cell_ids[-1]].span[1])
        out.append({
            'shape': shape,
            'cells': cell_ids,
            'span': span,
            'valid': ok_shape and ok_final,
            'reason': ('مقطع مرخّص' if ok_shape and ok_final else
                       'شكل غير مرخّص' if not ok_shape else
                       'CVCC/CVVCC وسط الكلمة بلا شدة مكتوبة'),
            'geminate_coda': geminate,
        })
    # همزة الوصل وسط الكلمة بلا حركة مكتوبة: تحقيقها الصوتي غير مشاهَد (عقد: المكتوب فقط).
    # الخلية محفوظة، والشكل المعروض مؤقت، ويُسجَّل التحقيق معلّقًا على المقطع السابق لها.
    for s in out:
        s['pending'] = []
    kind_of = {'WASLA_MIDWORD_SILENT': 'WASLA_MIDWORD_UNREALIZED',
               'ALIF_MIDWORD_UNCARRIED': 'ALIF_MIDWORD_UNREALIZED',
               'INITIAL_VOWEL_UNWRITTEN': 'INITIAL_VOWEL_UNREALIZED'}
    for p in cells:
        if p.vowel or not any(f in p.flags for f in UNWRITTEN_SILENT_FLAGS):
            continue
        kind = next(kind_of[f] for f in kind_of if f in p.flags)
        prev = [s for s in out if s['span'][0] <= p.span[0]]
        tgt = prev[-1] if prev else (out[0] if out else None)
        if tgt is not None:
            tgt['pending'].append({'cell': p.idx, 'kind': kind, 'status': 'PENDING',
                                   'shape_provisional': True})
    return out, residue


# ---------------------------------------------------------------- المرشحون (بذرة)
# مدخل معجمي: الكتابة المرجعية، والصنف، والبناء، والوظيفة، ومصدر الشاهد.
# لا تُعد هذه القائمة مستنفدة، فلا يصدر عنها ترخيص قطعي.
LEXICON = [
    dict(word='لَيْتَ', cls='حرف', built='مبني', role='عامل', witness='باب الحروف المشبهة بالفعل', exhaustive=False),
    dict(word='لَيْسَ', cls='فعل', built='مبني', role=None, witness='فعل ماضٍ ناقص مبني', exhaustive=False),
    dict(word='بَيْتَ', cls='اسم', built='معرب', role=None, witness='اسم في استعماله الموافق', exhaustive=False),
    dict(word='مَا', cls='حرف', built='مبني', role=None, witness='حرف نافٍ', exhaustive=False),
    dict(word='مَا', cls='اسم', built='مبني', role=None, witness='اسم موصول', exhaustive=False),
    dict(word='قَدْ', cls='حرف', built='مبني', role=None, witness='حرف تحقيق', exhaustive=False),
    dict(word='قَدْ', cls='اسم', built='مبني', role=None, witness='اسم فعل', exhaustive=False),
    dict(word='مِنْ', cls='حرف', built='مبني', role='عامل', witness='حرف جر', exhaustive=False),
    dict(word='الَّذِي', cls='اسم', built='مبني', role=None, witness='اسم موصول', exhaustive=False),
    dict(word='إِلَيَّ', cls='حرف', built='مبني', role='عامل', witness='حرف جر مع ياء المتكلم', exhaustive=False),
]


def _key(word):
    return tuple((c.carrier, c.vowel, c.sukun, c.long) for c in build_cells(word))


def _boundary_fn(cs):
    s, r = syllabify(cs)
    return (not r) and all(x['valid'] for x in s)


def decide(word):
    """يعيد القرار مع كل المراحل. كل حقل يُستمد من المرحلة التي قبله."""
    cells = build_cells(word)
    sylls, residue = syllabify(cells)
    boundary_ok = not residue and all(s['valid'] for s in sylls)
    # الحدّ مثبت إن صحّ في كل احتمالات الحركة غير المكتوبة، ويُعلَّق إن تغيّر بتغيّرها
    _outs = unwritten_outcomes(cells, _boundary_fn)
    if _outs == {True}:
        boundary_ok = True
    mixed_unknown = _outs == {True, False}
    res = {'word': word, 'cells': [(c.idx, c.carrier, c.vowel, c.long, c.shadda, c.flags) for c in cells],
           'syllables': [(s['shape'], s['span'], s['valid'], s['reason']) for s in sylls],
           'residue': residue}
    if mixed_unknown:
        pend = [e for e in LEXICON if _key(e['word']) == _key(word)]
        res.update(status='PENDING', reason='الحدّ يتغيّر بحسب حركة غير مكتوبة: يُعلَّق',
                   candidates=[dict(cls=e['cls'], built=e['built'], role=e['role'], witness=e['witness'])
                               for e in pend])
        return res
    if not boundary_ok:
        bad = [s for s in sylls if not s['valid']]
        # بقايا تعود إلى خلية بلا حركة مكتوبة (وما يليها مباشرة): حالة معلّقة لا رفض، لأن المقطع
        # لم يتكوّن بعد بسبب حركة غير مكتوبة، ولا يُحكم عليه بالرفض بلا دليل مكتوب
        unwritten = {c.idx for c in cells if any(f in c.flags for f in UNWRITTEN_SILENT_FLAGS)}
        dependent = unwritten | {i + 1 for i in unwritten}
        if not bad and residue and all(t[1] in dependent for t in residue):
            # المرشحات المعجمية تبقى مذكورة (مطابقة المفتاح نفسه)، ولا تُرخَّص بها الحالة
            pend = [e for e in LEXICON if _key(e['word']) == _key(word)]
            res.update(status='PENDING', reason='بقايا معلّقة على حركة غير مكتوبة',
                       candidates=[dict(cls=e['cls'], built=e['built'], role=e['role'], witness=e['witness'])
                                   for e in pend])
            return res
        res.update(status='REJECTED', reason=bad[0]['reason'] if bad else 'بقايا', candidates=[])
        return res
    key = _key(word)
    cands = [e for e in LEXICON if _key(e['word']) == key]
    res['candidates'] = [dict(cls=e['cls'], built=e['built'], role=e['role'], witness=e['witness']) for e in cands]
    if not cands:
        res.update(status='NO_CANDIDATE', reason='غياب من قائمة غير مستنفدة ليس دليل رفض')
    elif len({e['cls'] for e in cands}) == 1 and len(cands) == 1:
        res.update(status='PENDING', reason='وجه واحد، ولم يثبت استنفاد البدائل')
    else:
        res.update(status='PENDING', reason='أكثر من وجه، والبدائل محفوظة')
    return res


def decide_from_syllables(word):
    """البوابة على ناتج التقطيع: تأخذ المقاطع التي يُنتجها syllables() وتبني منها الخلايا.
    لا تُطبَّق على نص المصحف مباشرة."""
    from syllab import syllables
    res = syllables(word)
    if res is None:
        return {'word': word, 'status': 'DIVINE_SKIPPED', 'reason': 'لفظ الجلالة', 'candidates': [], 'syllables': []}
    parts, shapes, bad, norm = res
    cells, sylls = [], []
    for part, shape in zip(parts, shapes):
        pc = build_cells(part)
        start = len(cells)
        for c in pc:
            c.idx = len(cells)
            cells.append(c)
        sylls.append((shape, (start, len(cells) - 1)))
    valid = (not bad) and all(sh in SIX and (k == len(sylls) - 1 or sh not in FINAL_ONLY or
             (k + 1 < len(sylls) and cells[sylls[k][1][1]].carrier == cells[sylls[k + 1][1][0]].carrier))
             for k, (sh, _) in enumerate(sylls))
    res_out = {'word': word, 'syllables': [(sh, sp, True, 'مقطع مرخّص') for sh, sp in sylls],
               'cells': [(c.idx, c.carrier, c.vowel, c.long, c.shadda, c.flags) for c in cells]}
    if not valid:
        res_out.update(status='REJECTED', reason='تقطيع غير مرخّص أو بقايا', candidates=[])
        return res_out
    key = tuple((c.carrier, c.vowel, c.sukun, c.long) for c in cells)
    cands = [e for e in LEXICON if _key(e['word']) == key]
    res_out['candidates'] = [dict(cls=e['cls'], built=e['built'], role=e['role'], witness=e['witness']) for e in cands]
    if not cands:
        res_out.update(status='NO_CANDIDATE', reason='غياب من قائمة غير مستنفدة ليس دليل رفض')
    else:
        res_out.update(status='PENDING', reason='وجه واحد، ولم يثبت استنفاد البدائل' if len(cands) == 1 else 'أكثر من وجه، والبدائل محفوظة')
    return res_out
