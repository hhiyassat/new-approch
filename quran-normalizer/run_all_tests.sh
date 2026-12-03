#!/usr/bin/env bash
# يشغّل كل المجموعات، ويخرج برمز غير صفر عند أي فشل داخل أي مجموعة.
set -u
cd "$(dirname "$0")"
status=0
for t in test_operator_tags.py test_syllable_peel.py test_peel.py test_pipeline.py gate_test.py test_suffix_diagnostic.py test_phi_letters.py test_linked.py test_tanwin_pending.py test_hamza_certificate.py test_origin_pairs.py test_dagger_trace.py test_structural_probe.py test_run_structural.py test_slot_geometry.py test_word_class_fixes.py test_mabniyat_usage.py test_unified_candidates.py test_origin_pairs.py test_identity_rules.py test_source_link.py test_source_map.py; do
  python3 "$t" > "/tmp/run_all_$t.log" 2>&1
  code=$?
  echo "$t exit=$code $(tail -1 "/tmp/run_all_$t.log")"
  if [ "$code" -ne 0 ]; then status=1; fi
done
exit $status
