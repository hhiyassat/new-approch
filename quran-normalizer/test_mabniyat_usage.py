# -*- coding: utf-8 -*-
"""اختبار تعارض الاستعمال: تاء القسم تدخل على الاسم، فلا تُعد سابقة فعلية. مدخل مصطنع لا يعتمد على المورد."""
import sys, os, importlib.util
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ['x']
spec = importlib.util.spec_from_file_location('mb', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mabniyat_bind.py'))
mb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mb)

ROW = {'headword': 'تَ', 'source_file': 'preposition_meanings.json', 'row_id': '11', 'role': 'PREFIX', 'category': ''}


def test_oath_ta_before_non_allah_host_is_usage_conflict():
    # تاء القسم لا تدخل إلا على لفظ الجلالة: مضيف غيره يجعل الإدخال مرفوضًا
    assert mb.function_check('تَ', 'PREFIX', ROW, 'تَ', host='رَبِّ').startswith('USAGE_CONFLICT')
    assert mb.function_check('تَ', 'PREFIX', ROW, 'تَ', host='حْسَبُ').startswith('USAGE_CONFLICT')


def test_oath_ta_before_allah_is_form_only_not_conflict():
    # المقابل الإيجابي: لفظ الجلالة بالرسم العثماني مع ٱ يقبل تاء القسم
    assert mb.function_check('تَ', 'PREFIX', ROW, 'تَ', host='ٱللَّهِ') == 'FORM_ONLY:OATH_PARTICLE_HOST_IS_ALLAH'
    assert mb.function_check('تَ', 'PREFIX', ROW, 'تَ', host='اللَّهِ') == 'FORM_ONLY:OATH_PARTICLE_HOST_IS_ALLAH'


def test_ta_without_host_is_ambiguous_not_conflict():
    assert mb.function_check('تَ', 'PREFIX', ROW, 'تَ', host=None).startswith('FORM_ONLY:AMBIGUOUS')


def test_mudari_ta_before_allah_is_usage_conflict():
    # تاء المضارعة لا تدخل إلا على الفعل: قبل لفظ الجلالة (اسم) تُرفض
    mud = dict(ROW, headword='تْ', source_file='x.json')
    assert mb.function_check('تْ', 'PREFIX', mud, 'تْ', host='ٱللَّهُ').startswith('USAGE_CONFLICT')


def test_other_prefix_entries_keep_form_only_label():
    other = dict(ROW, headword='بِ', source_file='preposition_meanings.json')
    assert mb.function_check('بِ', 'PREFIX', other, 'بِ', host='ٱللَّهِ').startswith('FORM_ONLY')


if __name__ == '__main__':
    fails = 0
    for name, fn in list(globals().items()):
        if name.startswith('test_') and callable(fn):
            try:
                fn(); print('PASS', name)
            except Exception as e:
                fails += 1; print('FAIL', name, type(e).__name__, str(e)[:200])
    print('ALL PASS' if not fails else f'{fails} FAILED')
    sys.exit(1 if fails else 0)
