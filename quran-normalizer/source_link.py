# -*- coding: utf-8 -*-
"""فحص ارتباط المصدر بالخلايا (A03): ليس إعادة نسخ للنص.

السجل: قائمة مدخلات {pos, char, status, cell}، حيث:
- status = COMPONENT: المحرف مربوط بخلية محددة (cell = فهرس الخلية في build_cells).
- status = SOURCE_ONLY: محرف محفوظ في السجل الجانبي، بصنف مصرّح به (class)، ولا يدّعي خلية.

يفشل الفحص إذا:
- فُقد محرف أو كُرّر أو بُدّل (الموضع يجب أن يطابق الخام).
- كان للكلمة خلايا ولم يُربط أي محرف بخلية (إعادة نسخ فقط).
- ربط محرف بخلية غير موجودة، أو غطّت الخلايا بعدًا غير كامل.
- صنف SOURCE_ONLY غير مصرّح به.
"""
import gate

ALLOWED_SOURCE_ONLY = {'ARTICLE_LAM_ELIDED', 'SILENT_ALIF', 'DIRECTION_MARK', 'NON_CELL_MARK', 'PUNCTUATION'}


def expected_record(word):
    """سجل مرجعي بُني من الخلايا نفسها: كل محرف حامل ينتمي للخلية، وعلاماته تتبعها."""
    cells = gate.build_cells(word)
    rec, ci, cell_i = [], 0, 0
    for pos, ch in enumerate(word):
        if cell_i < len(cells) and cells[cell_i].carrier == ch and ci == 0:
            rec.append({'pos': pos, 'char': ch, 'status': 'COMPONENT', 'cell': cell_i})
            cell_i += 1
        elif cell_i > 0 and rec and rec[-1]['status'] == 'COMPONENT':
            rec.append({'pos': pos, 'char': ch, 'status': 'COMPONENT', 'cell': cell_i - 1})
        else:
            rec.append({'pos': pos, 'char': ch, 'status': 'SOURCE_ONLY', 'class': 'NON_CELL_MARK'})
    return rec


def check_link(word, record):
    """يعيد (ok, reasons). لا يقبل السجل بمجرد أن نصه يطابق الكلمة."""
    reasons = []
    if [r['pos'] for r in record] != list(range(len(word))):
        reasons.append('POSITIONS_NOT_EXACT')
    if ''.join(r['char'] for r in record) != word:
        reasons.append('CHARS_NOT_SOURCE_ORDER')
    try:
        cells = gate.build_cells(word)
    except ValueError as e:
        return False, ['UNSUPPORTED_GLYPH: ' + str(e)]
    comp = [r for r in record if r['status'] == 'COMPONENT']
    for r in record:
        if r['status'] not in ('COMPONENT', 'SOURCE_ONLY'):
            reasons.append('UNKNOWN_STATUS')
        if r['status'] == 'SOURCE_ONLY' and r.get('class') not in ALLOWED_SOURCE_ONLY:
            reasons.append('UNDECLARED_SOURCE_ONLY_CLASS')
    if cells and not comp:
        reasons.append('NO_CELL_LINKED_COPY_ONLY')
    bad_cell = [r for r in comp if not (isinstance(r.get('cell'), int) and 0 <= r['cell'] < len(cells))]
    if bad_cell:
        reasons.append('CELL_REF_OUT_OF_RANGE')
    covered = {r['cell'] for r in comp if isinstance(r.get('cell'), int)}
    if cells and covered != set(range(len(cells))):
        reasons.append('CELLS_NOT_FULLY_COVERED')
    return (not reasons), reasons
