"""عقد المكتوب فقط: لا حركة مستنتجة، ولا خطأ على ألف الوسط بعد كسرة البادئة، والبقايا المعلّقة لا رفض."""
import sys
from gate import build_cells, decide, UNWRITTEN_SILENT_FLAGS
from pipeline import stage_cells, stage_syllables, stage_checks, stage_pending

FAILS = []
def check(cond, msg):
    if not cond:
        FAILS.append(msg); print('FAIL', msg)

# 1) لا حركة مستنتجة لأي ألف أو همزة وصل ابتدائية بلا حركة مكتوبة
for w in ['ٱلنَّاسِ', 'ٱلۡحَقُّ', 'الَّذِي', 'ٱلرَّحِيمِ']:
    cs = build_cells(w)
    check(all('INFERRED_VOWEL' not in c.flags for c in cs), f'INFERRED_VOWEL in {w}')
    check(cs[0].vowel is None and 'INITIAL_VOWEL_UNWRITTEN' in cs[0].flags, f'initial unwritten {w}')

# 2) بِالرَّجُلِ: لا خطأ، والألف الوسطى صامتة الحركة ومعلّقة
cs = build_cells('بِالرَّجُلِ')
alif = [c for c in cs if 'ALIF_MIDWORD_UNCARRIED' in c.flags]
check(len(alif) == 1 and alif[0].vowel is None, 'midword uncarried alif')
check(cs[0].carrier == 'ب' and cs[0].vowel == 'i', 'kasra on prefix kept as written')

# 3) البقايا المعلّقة: حالة PENDING لا REJECTED، والفحص لا يعدّها خطأ
r = decide('ٱلنَّاسِ')
check(r['status'] == 'PENDING', f"solar article status {r['status']}")
cells = stage_cells('ٱلنَّاسِ'); sy, res = stage_syllables(cells)
check(stage_checks(sy, res, cells) == [], 'pending residue must not be an error')
check(stage_pending(cells, res) == [1], 'pending residue id')

# 4) الترقيم المفصول لا يغيّر المكتوب: «تَنْجَحُوا.» بعد الفصل تُقبل ألفها الصامتة (واو الجماعة)
cs = build_cells('تَنْجَحُوا')
check(any('SILENT_ALIF_WAW_PLURAL' in c.flags for c in cs), 'waw plural silent alif after clean split')

# 5) ليس هناك فرع يجعل الترخيص يعتمد على حركة مستنتجة: كل خلية موسومة بالصمت لا تدخل التقطيع
for c in build_cells('ٱلنَّاسِ'):
    if any(f in c.flags for f in UNWRITTEN_SILENT_FLAGS):
        check(c.vowel is None, 'unwritten cell carries a vowel')

if FAILS:
    print(f'{len(FAILS)} FAILED'); sys.exit(1)
print('ALL PASS')
sys.exit(0)
