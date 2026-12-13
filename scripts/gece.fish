#!/usr/bin/env fish
# Kullanim: scripts/gece.fish [RUN_SAYISI] [BATCH_ADI]
# BATCH_ADI verilirse o batche run eklenir, verilmezse yeni batch acilir.
cd (dirname (status filename))/..; or exit 1
set runs 1
set -q argv[1]; and set runs $argv[1]
set -x PYTHONUNBUFFERED 1
set port (jq -r .base_url configs/models/profiles.json | string match -rg ":(\d+)/")
ss -ltn | grep -q ":$port "; and begin; echo "DURDU: port $port dolu"; exit 1; end
command -q bwrap; or begin; echo "DURDU: bwrap yok"; exit 1; end
if set -q argv[2]
    set batch $argv[2]
    test -f results/$batch/commit.txt; or begin; echo "DURDU: commit.txt yok"; exit 1; end
    set d (git diff --stat (cat results/$batch/commit.txt) HEAD -- cases runner configs | string collect)
else
    set d (git status --porcelain cases runner configs | string collect)
end
test -z "$d"; or begin; echo "DURDU: kod degismis"; echo $d; exit 1; end
rm -rf /tmp/bench_*
echo "BASLADI "(date)
if not set -q batch
    .cache/venv/bin/python runner/run_bench.py --runs $runs
    set batch (ls -t results | head -1)
    git rev-parse --short HEAD > results/$batch/commit.txt
end
for i in 1 2 3
    .cache/venv/bin/python runner/run_bench.py --runs $runs --resume $batch
end
.cache/venv/bin/python runner/update_leaderboard.py > /dev/null
echo "BITTI $batch "(date)
echo "Siradaki adim: manuel puanlari doldur, sonra: fish scripts/yayinla.fish $batch"
