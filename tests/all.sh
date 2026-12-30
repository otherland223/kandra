#!/usr/bin/env bash
# @relation(R-QUA-4, scope=file)
# All tests, side by side. Each works in its own temporary folder. Usage: tests/all.sh
cd "$(dirname "$0")/.." || exit 1; t=$(mktemp -d); trap 'rm -rf "$t"' EXIT; bad=0; names=(); pids=()
run() { names+=("$1"); "${@:2}" > "$t/$1" 2>&1 & pids+=($!); }
run register python3 tests/test_ledger.py
run plan-card python3 tests/test_plan_card.py
run data-store python3 tests/test_data_store.py
run scripts python3 tests/test_scripts.py
run install bash tests/test_install.sh
# @relation(R-QUA-1, scope=line)
run demo python3 demo/demo.py
for i in "${!pids[@]}"; do if wait "${pids[$i]}"; then echo "ok    ${names[$i]}"; else echo "WRONG ${names[$i]}"; cat "$t/${names[$i]}"; bad=1; fi; done
exit $bad
