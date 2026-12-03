# -*- coding: utf-8 -*-
"""سلسلة الأصل لكل وقوع: الخام ← الفصل والدمج ← NFC (على عناقيد) ← الخلايا ← المقاطع.

- الفصل والدمج: source_map.trace (عمليات مسمّاة، لكل جزء مدى خام).
- NFC: تطبيع Unicode قانوني، يُطبَّق على عناقيد (قاعدة + علاماتها اللاحقة) ثم يُتحقق من أنه يساوي NFC الكامل.
- تحويلات الهوية (قواعد المشروع ID-1..ID-6): تُحسب على جانب مستقل وتُسجَّل، ولا تدخل الخلايا.
  هذا تصريح بالواقع: خلايا التحليل تُبنى من NFC(الكلمة)، لا من هوية المطابقة.
- الخلايا: gate.build_cells. الربط بالمحرف: structural_probe.components (text_index → owner_cell).
- المحارف غير المربوطة بالخلايا: SOURCE_ONLY بصنف مرخّص فقط؛ الصنف غير المعروف يفشل الفحص.
"""
import copy, csv, os, sys, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import source_map as SM
import structural_probe as P
import gate
import identity_rules as IR
import report_ayah as RA

ALLOWED_SOURCE_ONLY = {'ARTICLE_LAM_NOT_IN_CELLS', 'SILENT_ALIF_NOT_IN_CELLS',
                       'SUKUN_ON_SILENT_ALIF_NOT_IN_CELLS', 'DIRECTIONAL_MARK_NON_PHONETIC'}


def clusters(s):
    """عناقيد: محرف غير علامة يبدأ عنقودًا، والعلامات (combining) تلحق بالعنقود السابق."""
    out = []
    for i, ch in enumerate(s):
        if out and unicodedata.combining(ch):
            out[-1][1] = i + 1
        else:
            out.append([i, i + 1])
    return [(a, b) for a, b in out]


def nfc_by_cluster(emitted):
    cl = clusters(emitted)
    parts, nf_ranges, pos = [], [], 0
    for a, b in cl:
        n = unicodedata.normalize('NFC', emitted[a:b])
        nf_ranges.append({'e0': a, 'e1': b, 'nf0': pos, 'nf1': pos + len(n)})
        parts.append(n)
        pos += len(n)
    nf = ''.join(parts)
    return nf, nf_ranges, nf == unicodedata.normalize('NFC', emitted)


def fired_identity_rules(emitted):
    """القواعد التي تغيّر هوية المطابقة لهذا الوقوع (جانب مستقل، لا يدخل الخلايا)."""
    nf = unicodedata.normalize('NFC', emitted)
    fired = []
    for r in IR.RULES:
        if r['kind'] in ('PROJECT', 'DELETE') and r['from'] in nf:
            fired.append(r['id'])
    return fired


def build(text):
    occ, dropped_tokens = SM.trace(text)
    chains = []
    for n, o in enumerate(occ, 1):
        emitted = ''.join(p['emitted'] for p in o['parts'])
        nf, ranges, nfc_ok = nfc_by_cluster(emitted)
        cells = gate.build_cells(nf)
        comps = P.components(nf)
        by_pos = {}
        for c in comps:
            by_pos.setdefault(c['text_index'], []).append(c)
        links = []
        for j, ch in enumerate(nf):
            owners = by_pos.get(j, [])
            if owners:
                links.append({'nf_pos': j, 'char': ch, 'status': 'COMPONENT',
                              'cells': sorted({c['owner_cell'] for c in owners}),
                              'comp_ids': [c['id'] for c in owners], 'kinds': [c['kind'] for c in owners]})
            else:
                links.append({'nf_pos': j, 'char': ch, 'status': 'SOURCE_ONLY', 'class': None})
        # تصنيف المحارف غير المربوطة بمنطق التقرير نفسه
        rec = RA.source_record(nf, [{'text_index': j} for j, l in enumerate(links) if l['status'] == 'COMPONENT'])[0]
        for l, e in zip(links, rec):
            if l['status'] == 'SOURCE_ONLY':
                l['class'] = (e.get('class') or '').split(' ')[0]
        chains.append({
            'occurrence_id': f'2:282:{n}',
            'raw': [{'tok': p['tok'], 'raw_start': p['raw_start'], 'raw_end': p['raw_end'],
                     'source': p['source'], 'emitted': p['emitted'], 'op': p['op']} for p in o['parts']],
            'dropped': o['dropped'],
            'emitted': emitted,
            'nfc': {'nf': nf, 'clusters': ranges, 'cluster_equals_global': nfc_ok},
            'identity_side_channel': {'rules': fired_identity_rules(emitted), 'used_for_cells': False},
            'cells': [{'idx': c.idx, 'carrier': c.carrier} for c in cells],
            'links': links,
        })
    return chains


ORDER = ['raw', 'join', 'nfc', 'cells']


def check(chain, text):
    """يعيد قائمة أسباب الفشل (فارغة = ناجح). كل مرحلة تُفحص بشرطها."""
    r = []
    emitted, nf, links, cells = chain['emitted'], chain['nfc']['nf'], chain['links'], chain['cells']
    # 1) الخام: كل جزء يطابق مداه في النص الأصلي
    for p in chain['raw']:
        if text[p['raw_start']:p['raw_end']] != p['source']:
            r.append('RAW_SPAN_MISMATCH')
    if ''.join(p['emitted'] for p in chain['raw']) != emitted:
        r.append('JOIN_OUTPUT_MISMATCH')
    # 2) NFC: العناقيد تغطي الكلمة، وتطابق NFC الكامل
    rng = chain['nfc']['clusters']
    if not rng or rng[0]['e0'] != 0 or rng[-1]['e1'] != len(emitted) or any(
            rng[k]['e1'] != rng[k + 1]['e0'] for k in range(len(rng) - 1)):
        r.append('CLUSTERS_NOT_COVERING')
    if not chain['nfc']['cluster_equals_global']:
        r.append('CLUSTER_NFC_NOT_GLOBAL')
    if unicodedata.normalize('NFC', emitted) != nf:
        r.append('NFC_MISMATCH')
    # 3) الخلايا: كل محرف في NFC مرة واحدة وبترتيبه
    if [l['nf_pos'] for l in links] != list(range(len(nf))):
        r.append('LINK_POSITIONS_NOT_EXACT')
    if ''.join(l['char'] for l in links) != nf:
        r.append('LINK_CHARS_NOT_SOURCE_ORDER')
    linked_cells = set()
    for l in links:
        if l['status'] == 'COMPONENT':
            cs = l.get('cells') or []
            if not cs or any(not (isinstance(x, int) and 0 <= x < len(cells)) for x in cs):
                r.append('CELL_REF_OUT_OF_RANGE')
            else:
                linked_cells.update(cs)
        elif l['status'] == 'SOURCE_ONLY':
            if l.get('class') not in ALLOWED_SOURCE_ONLY:
                r.append('UNDECLARED_SOURCE_ONLY_CLASS')
        else:
            r.append('UNKNOWN_STATUS')
    if cells and linked_cells != set(range(len(cells))):
        r.append('CELLS_NOT_FULLY_LINKED')
    # 4) تحويلات الهوية لا تدخل الخلايا
    if chain['identity_side_channel']['used_for_cells']:
        r.append('IDENTITY_IN_CELLS_UNDECLARED')
    return sorted(set(r))


def mutations(chain):
    """إفسادات على نسخة من السلسلة. كل إفساد يجب أن يُكشف."""
    out = {}
    a = copy.deepcopy(chain); del a['links'][len(a['links']) // 2]; out['drop_link'] = a
    b = copy.deepcopy(chain); i = len(b['links']) // 2; b['links'][i], b['links'][i + 1] = b['links'][i + 1], b['links'][i]; out['swap_links'] = b
    c = copy.deepcopy(chain); c['links'].insert(1, copy.deepcopy(c['links'][0])); out['duplicate_link'] = c
    d = copy.deepcopy(chain); k = next(j for j, l in enumerate(d['links']) if l['status'] == 'COMPONENT')
    d['links'][k]['char'] = 'ا' if d['links'][k]['char'] != 'ا' else 'و'; out['hidden_char_change'] = d
    return out


def write_rows(chains, path):
    with open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['occurrence_id', 'raw_tokens', 'emitted', 'nf', 'cells', 'links', 'components', 'source_only', 'identity_rules_side_channel'])
        for c in chains:
            comp = sum(1 for l in c['links'] if l['status'] == 'COMPONENT')
            so = [f"{l['char']}@{l['nf_pos']}={l['class']}" for l in c['links'] if l['status'] == 'SOURCE_ONLY']
            w.writerow([c['occurrence_id'], len(c['raw']), c['emitted'], c['nfc']['nf'], len(c['cells']),
                        len(c['links']), comp, ' ; '.join(so), ' '.join(c['identity_side_channel']['rules'])])
