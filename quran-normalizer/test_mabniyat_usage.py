# -*- coding: utf-8 -*-
"""اختبار تعارض الاستعمال: تاء القسم تدخل على الاسم، فلا تُعد سابقة فعلية. مدخل مصطنع لا يعتمد على المورد."""
import sys, os, importlib.util
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ['x']
spec = importlib.util.spec_from_file_location('mb', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mabniyat_bind.py'))
mb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mb)

ROW = {'headword': 'تَ', 'source_file': 'preposition_meanings.json', 'row_id': '11', 'role': 'PREFIX', 'category': ''}


def test_name_only_entry_on_verb_prefix_is_usage_conflict():
    assert mb.function_check('تَ', 'PREFIX', ROW, 'تَ').startswith('USAGE_CONFLICT')


def test_other_prefix_entries_keep_form_only_label():
    other = dict(ROW, headword='بِ', source_file='preposition_meanings.json')
    assert mb.function_check('بِ', 'PREFIX', other, 'بِ').startswith('FORM_ONLY')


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
