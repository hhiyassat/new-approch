# -*- coding: utf-8 -*-
"""خريطة الأصل (M1): تتبع كل وقوع إلى مواضعه في النص الخام، عبر تحويلات join_split_maqsura.

لكل وقوع: أجزاء، لكل جزء: فهرس الكلمة الخام، وموضعه في النص الكامل، ونص المصدر، والنص المُخرَج، والعملية.
العمليات المسموحة مُعلنة في OPS مع أثرها. أي تحويل خارج هذه العمليات يُفشل التحقق.
المخرجات الكلية مطابقة لـ join_split_maqsura؛ الخريطة لا تغيّر نتائج الطبقات، بل تشهد لها.
"""
import re
import dagger_normalize as D

OPS = {
    'EXACT': 'الجزء يُخرج كما هو من المصدر (emitted == source)',
    'VOCATIVE_SPLIT': 'حرف النداء يَٰٓ يُفصل كلفظة مستقلة؛ المصدر يبقى كما هو',
    'VOCATIVE_REST_REWRITE': 'بعد يَٰٓ: ٔ (همزة فوق الألف، U+0654) تُستبدل بحرف ء؛ تغيير تمثيل معلن',
    'MAQSURA_JOIN': 'ى منفصلة تُلحق بالوقوع السابق دون تغيير في الحروف',
    'TANWIN_ALIF_DROPPED': 'ألف التنوين الصامتة المنفصلة تُحذف من الوقوع؛ تُسجّل كحذف معلن لا كفقد صامت',
}
_VOC = D._VOCATIVE_YA


def trace(text):
    """يعيد (الوقوعات، الرموز الخام). الوقوعات تطابق join_split_maqsura حرفيًا."""
    toks = [(m.start(), m.group()) for m in re.finditer(r'\S+', text)]
    occ, out_texts = [], []
    for ti, (off, w) in enumerate(toks):
        core = re.sub('[' + D.MARK_CLASS + ']', '', w)
        voc = _VOC.match(w)
        if voc:
            part1 = {'tok': ti, 'raw_start': off, 'raw_end': off + voc.end(),
                     'source': w[:voc.end()], 'emitted': 'يَٰٓ', 'op': 'VOCATIVE_SPLIT'}
            occ.append({'parts': [part1], 'dropped': []})
            out_texts.append('يَٰٓ')
            rest_src = w[voc.end():]
            rest = rest_src
            if rest.startswith(D.FATHA + 'ٔ' + D.ALIF):
                rest = D.HAMZA + D.FATHA + D.ALIF + rest[3:]
                op = 'VOCATIVE_REST_REWRITE'
            else:
                op = 'EXACT'
            if rest:
                occ.append({'parts': [{'tok': ti, 'raw_start': off + voc.end(), 'raw_end': off + len(w),
                                       'source': rest_src, 'emitted': rest, 'op': op}], 'dropped': []})
                out_texts.append(rest)
            continue
        if occ and core == 'ى':
            occ[-1]['parts'].append({'tok': ti, 'raw_start': off, 'raw_end': off + len(w),
                                     'source': w, 'emitted': w, 'op': 'MAQSURA_JOIN'})
            out_texts[-1] = out_texts[-1] + w
        elif occ and core == 'ا' and any(c in out_texts[-1] for c in ('ࣰ', 'ً')):
            occ[-1]['dropped'].append({'tok': ti, 'raw_start': off, 'raw_end': off + len(w),
                                       'source': w, 'op': 'TANWIN_ALIF_DROPPED'})
        else:
            occ.append({'parts': [{'tok': ti, 'raw_start': off, 'raw_end': off + len(w),
                                   'source': w, 'emitted': w, 'op': 'EXACT'}], 'dropped': []})
            out_texts.append(w)
    return occ, toks


def emitted_words(occ):
    return [''.join(p['emitted'] for p in o['parts']) for o in occ]


def validate(text, occ):
    """يعيد (ok, أسباب). يتحقق من التغطية والترتيب والعمليات المعلنة، لا من صحة اللغة."""
    reasons = []
    toks = [(m.start(), m.group()) for m in re.finditer(r'\S+', text)]
    seen = {}
    for o in occ:
        for p in o['parts'] + o['dropped']:
            seen.setdefault(p['tok'], []).append(p)
    for ti, (off, w) in enumerate(toks):
        parts = seen.get(ti, [])
        if not parts:
            reasons.append(f'TOKEN_NOT_COVERED:{ti}')
            continue
        if ''.join(p['source'] for p in parts) != w:
            reasons.append(f'SOURCE_NOT_EXACT_CONCAT:{ti}')
    for o in occ:
        for p in o['parts']:
            if p['op'] not in OPS:
                reasons.append('UNDECLARED_OP:' + str(p['op']))
            if p['op'] == 'EXACT' and p['emitted'] != p['source']:
                reasons.append(f'HIDDEN_CHANGE:{p["tok"]}')
        for p in o['dropped']:
            if p['op'] != 'TANWIN_ALIF_DROPPED':
                reasons.append('UNDECLARED_DROP:' + str(p['op']))
    order = [p['raw_start'] for o in occ for p in o['parts']]
    if order != sorted(order):
        reasons.append('ORDER_BROKEN')
    if len(set(order)) != len(order):
        reasons.append('DUPLICATE_PART')
    return (not reasons), reasons
