# -*- coding: utf-8 -*-
"""شدة إدغام المتماثلين (د ت): علامة تُحذف بلا أثر في الخلايا، لا فكّ ولا قراءة صرفية (قرار المالك)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gate

def test_idgham_shadda_has_no_split_and_is_recorded():
    cells = gate.build_cells('عَبَدتُّمۡ')
    assert [c.shadda for c in cells] == [None] * len(cells)
    t = [c for c in cells if c.carrier == 'ت'][0]
    assert t.vowel == 'u' and not t.sukun and 'IDGHAM_SHADDA_NO_EFFECT' in t.flags

def test_other_shadda_still_splits():
    # شدة الصرفية الوسطى بغير الدال والتاء تبقى كما هي
    assert any(c.shadda == 'first' for c in gate.build_cells('عَلَّمَ'))

if __name__ == '__main__':
    fails = 0
    for name, fn in list(globals().items()):
        if name.startswith('test_') and callable(fn):
            try: fn(); print('PASS', name)
            except Exception as e: fails += 1; print('FAIL', name, type(e).__name__, e)
    print('ALL PASS' if not fails else f'{fails} FAILED')
    sys.exit(1 if fails else 0)
    sys.exit(1 if fails else 0)
