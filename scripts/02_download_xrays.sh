#!/bin/zsh
# Download knee X-ray archives from an NDA package (default 1251006, OAIBaselineImages, personal copy)
# with the official nda-tools CLI, then retry only the files that failed.
#
# Usage: scripts/02_download_xrays.sh <links_file> [max_attempts] [threads] [package_id]
#   links_file: data/manifests/links_baseline_bpa_727.txt or links_baseline_bpa_all.txt (package 1251006),
#               data/manifests/links_v06_bpa_cohort.txt (package 1251256, OAI48MonthImages),
#               data/manifests/links_v01_bpa_cohort.txt (package 1251260, OAI12MonthImages)
#
# Files land in data/raw/nda_xray_archives/<DOWNLOAD_ALIAS>. downloadcmd skips files that
# already exist and resumes *.partial files, so re-running never re-downloads finished archives.
# caffeinate keeps the Mac awake; the earlier run stopped mid-way with 6 open .partial files
# (= its 6 worker threads) and no recorded errors, i.e. the process was interrupted.
# Throughput is per-connection latency bound (~0.25 MB/s per thread from Turkey), so use ~16 threads.
set -u
ROOT="${0:A:h:h}"
LINKS="${1:?links file required}"
MAX_ATTEMPTS="${2:-4}"
THREADS="${3:-6}"
PACKAGE="${4:-1251006}"
DEST="$ROOT/data/raw/nda_xray_archives"
LOGDIR="$ROOT/logs"
mkdir -p "$DEST" "$LOGDIR"
LINKS="${LINKS:A}"

attempt=1
current="$LINKS"
while (( attempt <= MAX_ATTEMPTS )); do
  log="$LOGDIR/download_$(date +%Y%m%dT%H%M%S)_attempt${attempt}.log"
  echo "[$(date)] attempt $attempt using $current -> $log"
  caffeinate -i ~/nda_env/bin/downloadcmd -dp "$PACKAGE" -t "$current" -d "$DEST" -wt "$THREADS" > "$log" 2>&1
  failed=$(grep -o "failed_s3_links_file_[^ ]*\.csv" "$log" | tail -1)
  errors=$(grep -o "Total errors encountered: [0-9]*" "$log" | tail -1 | grep -o "[0-9]*$")
  echo "[$(date)] attempt $attempt finished; errors=${errors:-unknown}"
  if [[ "${errors:-x}" == "0" ]]; then
    echo "[$(date)] all requested files downloaded"
    exit 0
  fi
  if [[ -n "$failed" && -s "$HOME/NDA/nda-tools/downloadcmd/logs/$failed" ]]; then
    current="$LOGDIR/retry_links_attempt${attempt}.txt"
    cp "$HOME/NDA/nda-tools/downloadcmd/logs/$failed" "$current"
  fi
  (( attempt++ ))
  sleep 30
done
echo "[$(date)] stopped after $MAX_ATTEMPTS attempts; run scripts/03_verify_archives.py to see what is missing"
exit 1
