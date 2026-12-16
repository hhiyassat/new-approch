"""اختبارات فصل علامات الترقيم: الحروف والحركات لا تتغير، والمواضع محفوظة."""
import sys
from input_normalize import normalize_line, split_token

def check(cond, msg):
    if not cond:
        print('FAIL', msg); sys.exit(1)

# كلمة بترقيم في الآخر: الحروف والحركات تبقى كما هي
core, marks = split_token('الْبَيْتِ.')
check(core == 'الْبَيْتِ', 'core keeps harakat')
check(marks == [(len('الْبَيْتِ'), '.')], 'mark position recorded')

# علامة مستقلة تُحذف كليًّا وتُسجَّل
clean, log = normalize_line('بِسْمِ ؟ اللَّهِ')
check(clean == 'بِسْمِ اللَّهِ', 'standalone mark dropped from analysis')
check(any(x.get('dropped_token') for x in log), 'dropped token logged')

# الجمل بلا ترقيم لا تتغير
clean, log = normalize_line('بِالرَّجُلِ ٱلۡعَدۡلِ')
check(clean == 'بِالرَّجُلِ ٱلۡعَدۡلِ' and log == [], 'no-punct line unchanged')

# علامة «ـ» التطويل وحركات القرآن (Mn/Mc) لا تُحذف
clean, log = normalize_line('مُّسَمًّى ـ')
check('ـ' in clean and 'ّ' in clean, 'tatweel and harakat kept')
print('PASS test_input_normalize')
