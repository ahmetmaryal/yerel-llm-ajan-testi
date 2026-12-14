#!/usr/bin/env fish
# Kullanim: [CASES="eleme"] [MODELS="a b"] [FORCE=1] fish scripts/gece.fish [RUN_SAYISI] [BATCH_ADI]
cd (dirname (status filename))/..; or exit 1
set runs 1
set -q argv[1]; and set runs $argv[1]
if not set -q argv[2]; and not set -q NEW
    echo "DURDU: BATCH_ADI verilmedi. Yeni batch icin: NEW=1 fish scripts/gece.fish RUN_SAYISI"; exit 1
end
set -x PYTHONUNBUFFERED 1
set extra
set -q CASES; and set extra $extra --cases (string split " " $CASES)
set -q MODELS; and set extra $extra --models (string split " " $MODELS)
set port (jq -r .base_url configs/models/profiles.json | string match -rg ":(\d+)/")
ss -ltn | grep -q ":$port "; and begin; echo "DURDU: port $port dolu"; exit 1; end
command -q bwrap; or begin; echo "DURDU: bwrap yok"; exit 1; end
set tok (jq -c -f scripts/maxtokens.jq configs/harness/models.json)
if set -q argv[2]
    set batch $argv[2]
    if not set -q FORCE
        test -f results/$batch/commit.txt; or begin; echo "DURDU: commit.txt yok (eski batch)"; exit 1; end
        test -f results/$batch/maxtokens.json; or begin; echo "DURDU: maxtokens.json yok (eski batch)"; exit 1; end
        test "$tok" = (cat results/$batch/maxtokens.json); or begin; echo "DURDU: maxTokens degismis: $tok"; exit 1; end
        set d (git diff --stat (cat results/$batch/commit.txt) HEAD -- cases runner configs | string collect)
        test -z "$d"; or begin; echo "DURDU: kod degismis (FORCE=1 ile gec)"; echo $d; exit 1; end
    end
else
    set d (git status --porcelain cases runner configs scripts | string collect)
    test -z "$d"; or begin; echo "DURDU: commitlenmemis degisiklik var"; echo $d; exit 1; end
    set batch (date +%Y%m%d_%H%M%S)
    mkdir -p results/$batch
    git rev-parse --short HEAD > results/$batch/commit.txt
    echo $tok > results/$batch/maxtokens.json
end
rm -rf /tmp/bench_*
echo "BASLADI $batch "(date)
for i in 1 2 3
    .cache/venv/bin/python runner/run_bench.py --runs $runs --resume $batch $extra
end
.cache/venv/bin/python runner/update_leaderboard.py > /dev/null
echo "BITTI $batch "(date)
echo "Sonraki adim: manuel puanlari doldur, sonra: fish scripts/yayinla.fish $batch"
