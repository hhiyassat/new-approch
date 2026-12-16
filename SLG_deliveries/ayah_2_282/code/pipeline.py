# -*- coding: utf-8 -*-
"""
خط المعالجة: النص المكتوب → الخلايا → المقاطع → الفحوص → التصنيف (مشتق/مبني).
المشتق والمبني يُحسبان بعد التقطيع فقط، ولا يدخلان في أي مرحلة قبله.
"""
from gate import build_cells, syllabify
from classify_derived import classify
from peel import analyze as peel_analyze


def stage_cells(word):
    """النص المكتوب ← خلايا الحرف والحركة (يرفع ValueError على رمز غير مدعوم)."""
    return build_cells(word)


def stage_syllables(cells):
    """الخلايا ← المقاطع مع حدودها، والبقايا غير المقطّعة."""
    return syllabify(cells)


def stage_checks(sylls, residue, cells=None):
    """الفحوص: كل مقطع مرخّص، ولا بقايا. تُعيد قائمة الأخطاء (فارغة إن نجحت).
    إن مُرِّرت الخلايا، فالبقايا المعلّقة على حركة غير مكتوبة (عقد المكتوب فقط) ليست أخطاء،
    وتُعرض بـstage_pending."""
    pend = _pending_ids(cells, residue) if cells is not None else set()
    errors = [f'بقية: {t[1]}' for t in residue if t[1] not in pend]
    errors += [f"{s['shape']}: {s['reason']}" for s in sylls if not s['valid']]
    return errors


def _pending_ids(cells, residue):
    from gate import UNWRITTEN_SILENT_FLAGS
    unwritten = {c.idx for c in cells if any(f in c.flags for f in UNWRITTEN_SILENT_FLAGS)}
    dependent = unwritten | {i + 1 for i in unwritten}
    return {t[1] for t in residue if t[1] in dependent}


def stage_pending(cells, residue):
    """البقايا المعلّقة على حركة غير مكتوبة: معرّفات الخلايا (لا أخطاء)."""
    return sorted(_pending_ids(cells, residue))


def stage_classify(sylls):
    """بعد التقطيع فقط: مشتق إذا احتوى الشكل صامتين متتاليين، وإلا مبني."""
    return classify([s['shape'] for s in sylls])


def stage_peel(word, cells):
    """بعد التقطيع والفحوص: اقتراحات التقشير المرخّصة (لا تغيّر حالة الكلمة ولا التصنيف)."""
    return peel_analyze(word, cells)


def run(word):
    cells = stage_cells(word)
    sylls, residue = stage_syllables(cells)
    errors = stage_checks(sylls, residue)
    result = {'word': word, 'shapes': [s['shape'] for s in sylls], 'errors': errors,
              'peel': stage_peel(word, cells)}
    if errors:
        result['status'] = 'REJECTED'
        return result
    result['status'] = 'OK'
    result['kind'] = stage_classify(sylls)
    return result


if __name__ == '__main__':
    import sys
    for w in sys.argv[1:] or ['مِن']:
        print(run(w))
