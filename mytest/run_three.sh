#!/bin/bash
AGENT="$1"
ROOT=~/cs2680/assignment2
for i in 1 2 3; do
    MADSLOOP_REPO="$AGENT" TASKS_JSON="$ROOT/mytest/tasks.json" bash "$ROOT/evaluation_scripts/run_task.sh" 0 2> "$AGENT/screen_$i.txt"
    cp "$AGENT/madsLoop_logs/stock_report/run1.jsonl" "$AGENT/log_$i.jsonl"
    rm -rf /tmp/agent_test
    cp -r "$ROOT/mytest/stock_report" /tmp/agent_test
    (cd /tmp/agent_test && patch -s -p1 < "$AGENT/model_patch_stock_report.diff"; bash "$ROOT/mytest/stock_report_check/verify.sh")
done
