#!/usr/bin/env fish
# Kullanim: scripts/yayinla.fish BATCH_ADI
cd (dirname (status filename))/..; or exit 1
set -q argv[1]; or begin; echo "Kullanim: scripts/yayinla.fish BATCH_ADI"; exit 1; end
set b results/$argv[1]
test -d $b; or begin; echo "DURDU: $b yok"; exit 1; end
.cache/venv/bin/python runner/update_leaderboard.py > /dev/null
set o referans_sonuclar/ryzen5600_rx6700xt
mkdir -p $o
cp LEADERBOARD.md CASE_MATRIX.md leaderboard.json $b/comparison.md $b/commit.txt $o/
git add -A $o; and git commit -qm "referans sonuclari: $argv[1]"; and git push origin master
