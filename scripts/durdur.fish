#!/usr/bin/env fish
# Calisan batchi keser; sonuclar silinmez, scripts/gece.fish ile devam edilir.
cd (dirname (status filename))/..; or exit 1
pkill -f scripts/gece.fish; pkill -f runner/run_bench.py
sleep 1
pkill -f -- --session-dir; pkill -f bwrap
sleep 3
set port (jq -r .base_url configs/models/profiles.json | string match -rg ":(\d+)/")
set pid (ss -ltnp | string match -rg ":$port .*pid=(\d+)")
test -n "$pid"; and kill $pid
sleep 5
echo "port $port dinleyen: "(ss -ltn | grep -c ":$port ")
rm -rf /tmp/bench_*
