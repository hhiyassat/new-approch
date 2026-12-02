# -*- coding: utf-8 -*-
"""تصنيف الكلمة: صنف (اسم/فعل/حرف) + بناء (مبني/معرب/مؤجل)، وفق docs/جذع_الكلمة_القواعد.md القسم ١٢.
الأدلة: المعجم المغلق للمبنيات (lexicon/mabniyat.tsv)، والتنوين، وال، ثم PENDING. لا يعطي حكم تقشير."""
import csv, os, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
MK = set(chr(c) for c in range(0x064B, 0x0660)) | {chr(0x0670), chr(0x0640)} | set(chr(c) for c in range(0x06D6, 0x06ED)) | set(chr(c) for c in range(0x08D3, 0x08FF))
TAN = {'ً', 'ٌ', 'ٍ', 'ࣰ', 'ࣱ', 'ࣲ'}
PREF = ('و', 'ف', 'ب', 'ل', 'ك')
CLASS_OF = {'حرف جر': 'حرف', 'جزم': 'حرف', 'عطف': 'حرف', 'نصب': 'حرف', 'جواب': 'حرف', 'نواسخ': 'حرف',
            'اسم فعل': 'اسم', 'إشارة': 'اسم', 'ضمير': 'اسم', 'موصول': 'اسم', 'ظرف': 'اسم', 'كناية': 'اسم'}
AMBIG = {'شرط', 'نداء', 'استفهام'}   # قد تكون اسمًا أو حرفًا: لا تُحسم بالجدول وحده


def bare(w):
    s = ''.join(c for c in unicodedata.normalize('NFC', w) if c not in MK)
    return s.replace('ٱ', 'ا').replace('أ', 'ا').replace('إ', 'ا').replace('آ', 'ا').replace('ى', 'ي').replace('ة', 'ه').strip()


def _vocal(w):
    return ''.join(c for c in unicodedata.normalize('NFC', w) if c not in ('\u0640', '\u0671'))


# هوية الوقوع المشكولة: توحيد صور Unicode المتكافئة فقط (تكافؤ موثّق، لا حذف حركات).
#  ٱ (همزة وصل) ≡ ا ؛ U+08F0/08F1/08F2 ≡ ً/ٌ/ٍ ؛ U+06E1 (سكون صغير قرآني) ≡ U+0652 ؛ حذف التطويل.
_EQUIV = {'\u0671': '\u0627', '\u08F0': '\u064B', '\u08F1': '\u064C', '\u08F2': '\u064D', '\u06E1': '\u0652'}


def vid(w):
    """هوية مشكولة: NFC + التكافؤات أعلاه. لا تُحذف حركة ولا همزة ولا شدة."""
    t = unicodedata.normalize('NFC', w).replace('\u0640', '')
    return ''.join(_EQUIV.get(c, c) for c in t)


def _strict(w):
    """حروف الكلمة دون حركات، مع إبقاء الهمزات والشدة (لا تطابق كَأَنَّ كَانَ)."""
    s = ''.join(c for c in unicodedata.normalize('NFC', w) if c not in MK and c != '\u0640')
    return s.replace('ٱ', 'ا')


def _lexicon():
    lex, vocal = {}, {}
    with open(os.path.join(HERE, 'lexicon', 'mabniyat.tsv'), encoding='utf-8') as f:
        for r in csv.DictReader(f, delimiter='\t'):
            vocal.setdefault(vid(r['headword']), []).append(r['domain'])
    return lex, vocal


_LEX = None
_VOC = None


def _imperative(word):
    """فعل أمر: همزة وصل، ثم حرف ساكن، والكلمة تنتهي بسكون (ٱسۡكُنۡ)."""
    letters = [c for c in unicodedata.normalize('NFD', word)]
    marks_after = lambda i: [c for c in letters[i + 1:] if unicodedata.category(c) == 'Mn']
    base = [i for i, c in enumerate(letters) if unicodedata.category(c) != 'Mn']
    if len(base) < 3:
        return False
    first = base[1]
    second_has_sukun = '\u0652' in marks_after(first)[:2] or '\u06E1' in marks_after(first)[:2]
    last_marks = marks_after(base[-1])
    ends_sukun = '\u0652' in last_marks or '\u06E1' in last_marks
    return second_has_sukun and ends_sukun


def classify(word):
    global _LEX, _VOC
    if _LEX is None:
        _LEX, _VOC = _lexicon()
    # القرار للصنف من المشكول وحده. المطابقة المجردة تُسجَّل مرشحات ولا تحسم شيئًا.
    doms = _VOC.get(vid(word), [])
    if not doms and any(c in TAN for c in vid(word)):
        return {'word': word, 'class': 'اسم', 'build': 'معرب', 'evidence': 'TANWIN_STRUCTURAL'}
    cls = [CLASS_OF[d] for d in doms if d in CLASS_OF]
    if len(set(cls)) == 1:
        return {'word': word, 'class': cls[0], 'build': 'مبني', 'evidence': 'LEXICON:' + doms[0]}
    if any(d in AMBIG for d in doms):
        return {'word': word, 'class': 'مؤجل', 'build': 'مؤجل', 'evidence': 'AMBIGUOUS_LEXICON'}
    if word.startswith('\u0671') and _imperative(word):
        return {'word': word, 'class': 'فعل', 'build': 'مبني', 'evidence': 'IMPERATIVE_SHAPE'}
    if any(c in TAN for c in word):
        return {'word': word, 'class': 'اسم', 'build': 'معرب', 'evidence': 'TANWIN'}
    letters = ''.join(c for c in unicodedata.normalize('NFC', word) if c not in MK)
    rest = letters[1:] if (letters[:1] in PREF and len(letters) > 3) else letters   # سابقة واحدة فقط
    # المعرّف بـ«ال» أو بهمزة وصل ٱل فقط؛ همزة القطع في إلى و أن ليست تعريفًا
    if rest.startswith(('ال', 'ٱل')):
        return {'word': word, 'class': 'اسم', 'build': 'معرب', 'evidence': 'ARTICLE'}
    return {'word': word, 'class': 'مؤجل', 'build': 'مؤجل', 'evidence': 'NO_EVIDENCE'}


if __name__ == '__main__':
    import sys
    for w in sys.argv[1:]:
        print(classify(w))
