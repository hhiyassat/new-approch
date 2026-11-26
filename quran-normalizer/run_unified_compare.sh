#!/usr/bin/env bash
# أمر واحد: اختبارات المسار الموحّد، ثم المقارنة مع المسبار المحفوظ على سورة، وجدول الكلمات الخمس.
# الاستعمال: bash run_unified_compare.sh <quran_hafs.tsv> <out_dir> [sura]
set -eu
TSV="$1"; OUT="$2"; SURA="${3:-2}"
cd "$(dirname "$0")"
mkdir -p "$OUT"
python3 test_unified_candidates.py > "$OUT/test_unified.log"
if [ ! -f "$OUT/baseline/certificates.jsonl" ]; then
  python3 run_structural.py --tsv "$TSV" --sura "$SURA" --out "$OUT/baseline" > "$OUT/baseline_run.json"
fi
python3 compare_paths.py --tsv "$TSV" --sura "$SURA" --baseline "$OUT/baseline/certificates.jsonl" --out "$OUT/compare" > "$OUT/compare_summary.json"
python3 five_words_table.py "$OUT" > /dev/null
echo "OK: tests=$(tail -1 "$OUT/test_unified.log") compare=$OUT/compare five_words=$OUT/five_words_table.tsv"
