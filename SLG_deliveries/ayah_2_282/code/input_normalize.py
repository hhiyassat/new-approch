#!/usr/bin/env python3
"""فصل علامات الترقيم عن وحدات التحليل الصرفي، مع حفظها ومواضعها في النص الأصلي.

الاستعمال:
    python3 input_normalize.py <input.tsv> <clean.tsv> <sidecar.json>

المدخل: سطر لكل آية بصيغة «سورة<TAB>آية<TAB>نص» (كما في quran_hafs.tsv).
الخرج:
  - clean.tsv: النص نفسه بلا علامات ترقيم، والكلمات بترتيبها.
  - sidecar.json: لكل آية قائمة بعلامات الترقيم المحذوفة: الكلمة الأصلية، الرمز،
    موضعه في الكلمة، فهرس الكلمة في النص الأصلي والنص النظيف، والموضع داخل النص الأصلي.

المبدأ: حروف الكلمة والحركات لا تُمس؛ علامات الترقيم (فئة Unicode P*) تُحذف من
وحدة التحليل فقط. الكلمة التي لا يبقى فيها شيء بعد الحذف تُحذف، وتُسجَّل في السجل.
لا يُفترض أي معنى للعلامة، ولا تُستعمل قراءة وصل أو وقف.
"""
import json
import sys
import unicodedata

# علامات عربية شائعة ليست كلها في فئة P*؛ تُعامل علامات ترقيم بصراحة
EXTRA_PUNCT = {'،', '؛', '؟', '«', '»', '…'}


def is_punct(ch):
    return ch in EXTRA_PUNCT or unicodedata.category(ch).startswith('P')


def split_token(token):
    """→ (الحروف والحركات بلا ترقيم، [(الموضع داخل الكلمة الأصلية، الرمز)])."""
    kept, marks = [], []
    for pos, ch in enumerate(token):
        if is_punct(ch):
            marks.append((pos, ch))
        else:
            kept.append(ch)
    return ''.join(kept), marks


def normalize_line(text):
    """→ (النص النظيف، سجل العلامات لهذه الآية)."""
    clean_words, log = [], []
    offset = 0
    for orig_idx, token in enumerate(text.split(' ')):
        # موضع الكلمة في النص الأصلي (مع المسافة)
        base = offset
        offset += len(token) + 1
        if not token:
            continue
        core, marks = split_token(token)
        for pos, ch in marks:
            log.append({'orig_word_index': orig_idx, 'orig_text_offset': base + pos,
                        'mark': ch, 'word_pos': pos, 'word': token,
                        'codepoint': f'U+{ord(ch):04X}',
                        'name': unicodedata.name(ch, '?')})
        if core:
            clean_words.append(core)
        else:
            log.append({'orig_word_index': orig_idx, 'orig_text_offset': base,
                        'mark': None, 'word': token, 'dropped_token': True})
    return ' '.join(clean_words), log


def run(in_path, clean_path, sidecar_path):
    sidecar = {}
    with open(in_path, encoding='utf-8') as f, open(clean_path, 'w', encoding='utf-8', newline='') as out:
        for line in f:
            line = line.rstrip('\n')
            if not line.strip():
                continue
            parts = line.split('\t')
            if len(parts) != 3:
                raise ValueError(f'سطر بصيغة غير متوقعة: {line[:60]!r}')
            sura, ayah, text = parts
            clean, log = normalize_line(text)
            out.write(f'{sura}\t{ayah}\t{clean}\n')
            sidecar.setdefault(f'{sura}:{ayah}', []).extend(log)
    with open(sidecar_path, 'w', encoding='utf-8') as f:
        json.dump(sidecar, f, ensure_ascii=False, indent=1)
    return sidecar


if __name__ == '__main__':
    if len(sys.argv) != 4:
        print(__doc__)
        sys.exit(2)
    sc = run(sys.argv[1], sys.argv[2], sys.argv[3])
    n = sum(len(v) for v in sc.values())
    print(f'marks_recorded={n}')
