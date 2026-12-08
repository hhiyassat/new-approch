# -*- coding: utf-8 -*-
"""تقطيع الكلمة المطبّعة إلى مقاطع مرخّصة، مع رسم كل مقطع."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_licensed as cl
from dagger_normalize import normalize, is_divine

VOW = {'a': 'َ', 'u': 'ُ', 'i': 'ِ'}
LONG = {'aa': ('َ', 'ا'), 'uu': ('ُ', 'و'), 'ii': ('ِ', 'ي')}
SUK = 'ْ'


def _render_nuc(nuc):
    if nuc in LONG:
        v, l = LONG[nuc]
        return v + l
    return VOW.get(nuc, '')




def _render_cell_nuc(c):
    """حركة الخلية ومدّها مرسومين (للعرض وإعادة البناء في decide_from_syllables)."""
    if not c.vowel:
        return ''
    if c.long:
        return VOW[c.vowel] + {'a': 'ا', 'u': 'و', 'i': 'ي'}[c.vowel]
    return VOW[c.vowel]


def syllables(word):
    """→ (المقاطع المرسومة، الأشكال، المخالفات، النطق المطبّع) أو None للفظ الجلالة.

    مصدر التقطيع واحد: خلايا النص المكتوب (gate.build_cells) ثم gate.syllabify، وهو المعتمد في
    التقرير. لا يُقرأ الشكل من النطق المطبّع، لأن ذلك كان يُنتج مقاطع مختلفة للكلمة نفسها."""
    if is_divine(word):
        return None                    # لفظ الجلالة مستثنى
    import gate
    norm = normalize(word, mushaf=True)
    try:
        cells = gate.build_cells(word)
    except ValueError as e:
        return [], [], [('ERROR', str(e))], norm
    sy, residue = gate.syllabify(cells)
    out, shapes = [], []
    for s in sy:
        onset = cells[s['cells'][0]]
        txt = onset.carrier + _render_cell_nuc(onset) + ''.join(cells[c].carrier + SUK for c in s['cells'][1:])
        out.append(txt)
        shapes.append(s['shape'])
    bad = [('R', t[1]) for t in residue]
    return out, shapes, bad, norm


if __name__ == '__main__':
    for w in sys.argv[1:] or ['بِسۡمِ', 'ٱللَّهِ', 'ٱلرَّحۡمَٰنِ', 'ٱلرَّحِيمِ']:
        r = syllables(w)
        if r is None:
            print(w, '→ لا يُقطَّع'); continue
        o, sh, bad, norm = r
        print(w, '→', norm, '|', ' . '.join(o), '|', ' . '.join(sh), '| بقايا' if bad else '')
