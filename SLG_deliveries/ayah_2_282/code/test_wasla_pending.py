"""همزة الوصل وسط الكلمة بلا حركة مكتوبة: تبقى الخلية، ولا تُنتج حركة، ويُعلَّق تحقيقها (عقد المكتوب فقط)."""
import gate

def test_midword_wasla_unwritten_is_pending_and_unvoweled():
    word = 'فَٱكۡتُبُوهُۚ'
    cells = gate.build_cells(word)
    wasla = [c for c in cells if 'WASLA_MIDWORD_SILENT' in c.flags]
    assert len(wasla) == 1
    assert wasla[0].vowel is None, 'لا تُستنتج حركة لوصل غير مكتوب الحركة'
    sy, residue = gate.syllabify(cells)
    pend = [p for s in sy for p in s['pending']]
    assert len(pend) == 1 and pend[0]['kind'] == 'WASLA_MIDWORD_UNREALIZED'
    assert pend[0]['shape_provisional'] is True
    assert pend[0]['cell'] == wasla[0].idx

def test_no_pending_without_midword_wasla():
    cells = gate.build_cells('عَلَّمَ')
    sy, _ = gate.syllabify(cells)
    assert all(s['pending'] == [] for s in sy)

if __name__ == '__main__':
    test_midword_wasla_unwritten_is_pending_and_unvoweled()
    test_no_pending_without_midword_wasla()
    print('ALL PASS')
