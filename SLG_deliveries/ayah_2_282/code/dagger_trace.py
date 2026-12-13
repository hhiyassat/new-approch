# -*- coding: utf-8 -*-
"""تتبّع التطبيع: يستدعي خطوات normalize() نفسها بالترتيب نفسه، ويحفظ لكل خطوة الدخل والخرج ومجالات التغيير.
الشهادة: دخل كل خطوة = خرج السابقة، وناتج آخر خطوة = normalize(). قراءة فقط، لا يغيّر normalize()."""
import difflib
from collections import Counter
import dagger_normalize as D

STEPS = [
    ('normalize_vocative_ya', lambda t, c: D.normalize_vocative_ya(t, c)),
    ('normalize_imperative_wasla', lambda t, c: D.normalize_imperative_wasla(t, c)),
    ('normalize_quran_marks', lambda t, c: D.normalize_quran_marks(t, c)),
    ('normalize_article', lambda t, c: D.normalize_article(t, c)),
    ('normalize_alif_hamza', lambda t, c: D.normalize_alif_hamza(t, c)),
    ('normalize_wasla', lambda t, c: D.normalize_wasla(t, c)),
    ('normalize_silent_waw_alif', lambda t, c: D.normalize_silent_waw_alif(t, c)),
    ('normalize_hamza_on_alif', lambda t, c: D.normalize_hamza_on_alif(t, c)),
    ('normalize_dagger_alif', lambda t, c: D.normalize_dagger_alif(t, c)),
    ('normalize_tanwin_orthographic_alif', lambda t, c: D.normalize_tanwin_orthographic_alif(t, c)),
    ('split_shadda', lambda t, c: D.split_shadda(t, c, mushaf=False)),
    ('normalize_sukun', lambda t, c: D.normalize_sukun(t, c)),
    ('normalize_tanwin', lambda t, c: D.normalize_tanwin(t, c)),
]


def _spans(a, b):
    """مجالات التغيير: لكل منطقة غير متطابقة، مجالها في الدخل ومجالها في الخرج."""
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag != 'equal':
            out.append({'op': tag, 'in': (i1, i2), 'out': (j1, j2), 'in_text': a[i1:i2], 'out_text': b[j1:j2]})
    return out


def normalize_traced(text, counts=None):
    counts = Counter() if counts is None else counts
    trace = []
    cur = text
    if D.is_divine(text):
        return None, trace
    for name, fn in STEPS:
        nxt = fn(cur, counts)
        trace.append({'step': name, 'in': cur, 'out': nxt, 'changes': _spans(cur, nxt)})
        cur = nxt
    return cur, trace


def verify_chain(text, trace, expected):
    """يفشل إذا انقطع التسلسل، أو لم يكن الدخل الأول هو النص، أو لم يطابق الناتج النهائي المرجع."""
    prev = text
    for k, rec in enumerate(trace):
        if rec['in'] != prev:
            return False, f'انقطاع السلسلة عند الخطوة {k} ({rec["step"]})'
        prev = rec['out']
    if prev != expected:
        return False, 'الناتج النهائي لا يطابق normalize()'
    return True, 'ok'
