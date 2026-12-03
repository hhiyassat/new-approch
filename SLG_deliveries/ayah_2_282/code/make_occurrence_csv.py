# -*- coding: utf-8 -*-
"""يحوّل out/ayah_matrix.json إلى out/occurrences_282.csv: صف واحد لكل وقوع."""
import csv, json, sys
src, dst = sys.argv[1], sys.argv[2]
d = json.load(open(src, encoding='utf-8'))
cols = ['occurrence_id', 'position', 'source_word_vocalized', 'status', 'cells (idx:carrier:identity:marks)',
        'syllables (shape[cells])', 'residue', 'source_preserved (full record)', 'source_note',
        'candidates (id:prefix|remainder|suffix:verdict:reasons|pending)', 'candidates_with_suffix_count',
        'open_count', 'rejected_count', 'not_proposed_count', 'identity_matches (candidate:part:status:file:row_id:headword)',
        'missing_conditions_sample', 'errors', 'source_only_chars (char@pos=class)']
with open(dst, 'w', encoding='utf-8', newline='') as f:
    w = csv.writer(f); w.writerow(cols)
    for r in d['words']:
        cells = ' ; '.join(f"{c['idx']}:{c['carrier']}:{c['identity'][1] or ''}{'ْ' if c['identity'][2] else ''}{'*' if c['identity'][3] == 2 else ''}:{'|'.join(c['marks'])}" for c in r['cells'])
        sy = ' . '.join(f"{s['shape']}{s['cells']}" for s in r['syllables'])
        cands = ' ; '.join(f"{c['id']}:{c['prefix'] or '-'}|{c['remainder']}|{c['suffix'] or '-'}:{c['verdict']}:{' / '.join(c['reasons'] + c['pending'])}" for c in r['candidates'])
        binds = ' ; '.join(f"{b['candidate_id']}:{b['part']}:{b['binding_status']}:{b['source_file'] or '-'}:{b['row_id'] or '-'}:{b['entry_headword'] or '-'}" for b in r['bindings'] if b['binding_status'] == 'IDENTITY_MATCH')
        miss = next((b['conditions_missing'] for b in r['bindings'] if b['binding_status'] == 'IDENTITY_MATCH'), '')
        cnt = r['counts']
        w.writerow([r['occurrence_id'], r['position'], r['word_original'], r['status'], cells, sy, ' '.join(r['residue']),
                    r['source_preserved'], r['source_note'], cands, sum(1 for c in r['candidates'] if c['suffix']),
                    cnt.get('OPEN', 0), cnt.get('REJECTED', 0), cnt.get('NOT_PROPOSED', 0), binds, miss,
                    r['cell_error'] or r['syllable_error'], ' ; '.join(f"{e['char']}@{e['pos']}={e['class']}" for e in r.get('source_only', []))])
