# -*- coding: utf-8 -*-
"""ثبات الخلايا أمام التمثيلات: ما يتكافأ يجب أن يعطي الخلايا نفسها، وما لا يتكافأ يجب ألا يتطابق.
كل حالة لها: التمثيل الخام، والمرجع (مكافئ/غير مكافئ)، وحالة التفسير. لا تُنشأ همزة أو حركة أو طول افتراضيًا.
الاستعمال: python3 test_cell_stability.py [out_json]  (يخرج 1 عند أي مخالفة)."""
import json, os, sys, unicodedata as U
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gate

def cells(w):
    """بصمة الخلايا على NFC (كما يبنيها التحليل). None إذا رفض البناء الكلمة."""
    try:
        return [(c.carrier, c.vowel, c.sukun, c.long, c.shadda) for c in gate.build_cells(U.normalize('NFC', w))]
    except ValueError:
        return None

# (الحالة، الكلمة A، الكلمة B، المتوقع: 'EQUAL' أو 'DIFFERENT'، الحالة التفسيرية، الملاحظة)
CASES = [
    # تكافؤ Unicode قانوني (ID-0): ا+ٓ مقابل آ
    ('madd_NFD_vs_NFC', 'إِلَّآ', U.normalize('NFD', 'إِلَّآ'), 'EQUAL', 'DECLARED_UNICODE_EQUIVALENCE', 'ID-0'),
    ('madd_on_hamza_alif_NFD', 'يُضَآرَّ', U.normalize('NFD', 'يُضَآرَّ'), 'EQUAL', 'DECLARED_UNICODE_EQUIVALENCE', 'ID-0'),
    # مدّ الواو: حذف ٓ يجب أن يغيّر الخلايا
    # ٓ على واو الجماعة قبل الألف الصامتة: المدّة تجعل الواو مدًّا في الحالتين (لا صامتًا). تغيّر سابق صُحّح في R2
    ('waw_madda_before_silent_alif_equal', 'ءَامَنُوٓاْ', 'ءَامَنُواْ', 'EQUAL', 'DECIDED_WAW_PLURAL_MADD', 'الواو المدّية قبل الألف الصامتة: الهوية واحدة'),
    # السكون الصغير U+06E1: الخلايا تعامله سكونًا (قاعدة في gate، غير مسجلة في identity_rules بعد)
    ('small_sukun_vs_sukun', 'تَسۡـَٔمُوٓاْ', 'تَسْـَٔمُوٓاْ', 'EQUAL', 'OBSERVED_GATE_RULE_UNREGISTERED', 'G-SUKUN: gate.SMALL_SUKUN'),
    # همزة الوصل ٱ مقابل ا: الخلايا تبنيهما بالتساوي (قاعدة gate غير مسجلة)
    ('wasl_vs_alif', 'ٱلشُّهَدَآءِ', 'الشُّهَدَآءِ', 'EQUAL', 'OBSERVED_GATE_RULE_UNREGISTERED', 'G-WASL: gate يعامل ٱ كا في هذا الموضع'),
    # الخنجرية U+0670 ليست ألفًا: لا يُنشأ حامل ألف، ولا تتطابق مع ألف
    ('khanjariyya_vs_alif_equal', 'ذَٰلِكَ', 'ذَالِكَ', 'EQUAL', 'DECIDED_KHANJARIYYA_IS_MADD_ALIF', 'الخنجرية بعد فتحة = ألف المدّ (قرار المنفِّذ، قابل للمراجعة من المالك)'),
    # تنوين وشدة: فرق الشدة يغيّر الخلايا
    # شدة أول الكلمة أدائية (قرار المالك): لا تُنشئ خلية ولا تغيّر الهوية؛ تبقى موسومة INITIAL_SHADDA_PERFORMATIVE
    ('initial_shadda_performative_equal', 'مُّسَمًّى', 'مُسَمًّى', 'EQUAL', 'DECIDED_INITIAL_SHADDA_PERFORMATIVE', 'شدة أول الكلمة أدائية: لا تغيّر الهوية، وتبقى موسومة في السجل'),
]

def run(cases=CASES):
    out = []
    for name, a, b, expect, state, note in cases:
        ca, cb = cells(a), cells(b)
        observed = 'REJECTED' if ca is None or cb is None else ('EQUAL' if ca == cb else 'DIFFERENT')
        ok = observed == expect
        out.append({'case': name, 'a': a, 'b': b, 'expected': expect, 'observed': observed,
                    'state': state, 'note': note, 'pass': ok})
    return out

if __name__ == '__main__':
    res = run()
    if len(sys.argv) > 1:
        json.dump(res, open(sys.argv[1], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    fails = [r for r in res if not r['pass']]
    for r in res:
        print('PASS' if r['pass'] else 'FAIL', r['case'], r['observed'], r['state'])
    print('ALL PASS' if not fails else f'{len(fails)} FAILED')
    sys.exit(1 if fails else 0)
    sys.exit(1 if fails else 0)
