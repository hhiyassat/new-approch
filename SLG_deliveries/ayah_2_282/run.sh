#!/usr/bin/env bash
# إعادة التشغيل: bash run.sh   (ينتج out/ من المدخلات في resources/ دون تعديل الشيفرة)
set -eu
cd "$(dirname "$0")"
mkdir -p out
python3 code/report_ayah.py resources/quran_hafs_input.tsv 2 282 out > out/run_stdout.json
python3 code/make_occurrence_csv.py out/ayah_matrix.json out/occurrences_282.csv
python3 code/slot_282.py resources/quran_hafs_input.tsv out
python3 code/source_map_282.py resources/quran_hafs_input.tsv out
python3 code/reconcile_282.py out/ayah_matrix.json out/slot_282.json out/reconcile_282.csv out/source_map_282.json
python3 code/run_chain_282.py resources/quran_hafs_input.tsv out
echo "OK: out/ayah_282.html و out/chain_282.html و out/source_chain_282.csv و out/chain_checks_282.json"
