# -*- coding: utf-8 -*-
"""تطبيق docs/جذع_الكلمة_القواعد.md على الكلمة: جذع = الأساس بعد نزع الزوائد المغلقة (قراءة فقط، لا حكم جذري).
المخرج: صنف، بناء، زوائد مرشّحة، جذع مرشّح، حكم (LICENSED / PENDING / WHOLE_BUILT / CONFLICT) وسببه."""
import unicodedata
from word_class import classify, bare

PROCLITIC = ('و', 'ف', 'ب', 'ل', 'ك')
VERB_PREFIX = ('أ', 'ن', 'ي', 'ت', 'س')
SUFFIX_NOUN = ('هما', 'هم', 'هن', 'ها', 'كما', 'كم', 'كن', 'نا', 'ني', 'ه', 'ك', 'ي')
UNDECIDED_ROOT_LETTER = {'و'}   # الواو النهائية أو الابتدائية قد تكون أصلية في الجذر


def _no_marks(w):
    return ''.join(c for c in unicodedata.normalize('NFC', w) if unicodedata.category(c) != 'Mn')


def stem_of(word):
    c = classify(word)
    b = bare(word)
    out = {'word': word, 'class': c['class'], 'build': c['build'], 'affixes': [], 'stem': None, 'verdict': None, 'reason': None}
    if c['build'] == 'مبني':
        out.update(stem=word, verdict='WHOLE_BUILT', reason='مبني: الكلمة كلها جذعها (القاعدة ٧)')
        return out
    if c['class'] == 'فعل' and c['evidence'] == 'IMPERATIVE_SHAPE':
        out.update(stem=_no_marks(word)[1:], verdict='WHOLE_VERB', reason='فعل أمر: همزة الوصل ليست زائدة في البنية')
        return out
    if c['class'] == 'اسم' and c['evidence'] == 'ARTICLE' and b.startswith('ال') and len(b) > 4:
        out.update(affixes=[('ال', 'ARTICLE')], stem=b[2:], verdict='LICENSED', reason='ال تُعالَج بالتطبيع، والبقية صالحة')
        return out
    if c['class'] == 'اسم' and c['evidence'] == 'TANWIN':
        if '\u064B' in word or '\u08F0' in word:      # تنوين فتح: الألف بعده وظيفتها غير مثبتة بعقد
            out.update(stem=word, verdict='PENDING', reason='تنوين فتح مع ألف: وظيفة الألف غير مثبتة بعقد، فلا يُرخَّص المقطع النهائي')
            return out
        out.update(stem=word, verdict='LICENSED', reason='اسم معرب بالتنوين: الكلمة جذعها')
        return out
    if c['class'] == 'اسم' and b[:1] in PROCLITIC and len(b) > 3:
        if b[0] in UNDECIDED_ROOT_LETTER:
            out.update(verdict='CONFLICT', reason='الواو قد تكون عاطفة أو أصلًا في الجذر، ولا دليل جذري')
        else:
            out.update(verdict='PENDING', reason=f'سابقة «{b[0]}» مرشّحة، والحسم يحتاج دليل جذر (القاعدة ٤)')
        return out
    if c['class'] == 'مؤجل':
        out.update(verdict='PENDING', reason='لا دليل على الصنف أو البناء')
        return out
    out.update(verdict='PENDING', reason='لا قاعدة مغلقة تنطبق')
    return out


if __name__ == '__main__':
    import csv, sys
    sys.path.insert(0, '.')
    from dagger_normalize import join_split_maqsura
    rows = list(csv.reader(open(sys.argv[1], encoding='utf-8'), delimiter='\t'))
    for w in join_split_maqsura(rows[0][2].split()):
        r = stem_of(w)
        print(f"{w:<14} | {r['class']:<6} | {r['build']:<6} | {r['verdict']:<11} | {r['reason']}")
