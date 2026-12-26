# Results: 10 tasks

Model: qwen/qwen3.6-35b-a3b. Score: **6/10 resolved**. Total cost of these runs: about $0.64.

| Task | Project | Result | Steps | Cost | Ended by | Why it failed |
|---|---|---|---|---|---|---|
| 0 | ansible, keywords | resolved | 61 | $0.069 | done | - |
| 1 | qutebrowser, subdomains | resolved | 50 | $0.055 | step limit (50) | - |
| 2 | ansible, use_netrc | resolved | 80 | $0.132 | step limit (80) | - |
| 3 | flipt, telemetry | resolved | 58 | $0.073 | done | - |
| 4 | qutebrowser, qtargs | resolved | 72 | $0.147 | done | - |
| 5 | openlibrary, get values | resolved | 10 | $0.008 | done | - |
| 6 | teleport, ReadAtMost | unresolved | 28 | $0.030 | done | Content exactly as long as the limit: agent returned success, test expects ErrLimitReached. The task is ambiguous here. |
| 7 | qutebrowser, Values | unresolved | 52 | $0.052 | done | repr printed `values=[...]`, test expects `vmap=odict_values([...])`. The label was not stated in the task. |
| 8 | ansible, remove login | unresolved | 57 | $0.050 | done | Test expects exact error wording that the task never gives. |
| 9 | protonmail, API errors | unresolved | 26 | $0.020 | done | Agent used a named export, test imports a default export. The task did not say which. |

## What I changed and what happened

| Problem | Change | Result |
|---|---|---|
| Agent never saw the requirements or interface (task 1) | `run_task.sh` now sends all three fields | 8 of 10 helper tests passed |
| Agent skipped the edge-case examples (task 1) | Rule 1: run every example | All helper tests passed |
| Helper was never connected to the real code (task 1) | Rule 2: check every behavior through the real code | Task 1 resolved |
| Task 0 ran out of steps with the cleanup half done | Step limit 50 -> 80 | Task 0 resolved in 61 steps |
| A slow `go build` crashed the run (task 3) | Timeout 30s -> 120s, returned to the agent as an error | Task 3 resolved |
| Agent guessed unstated details (tasks 7, 9) | Rule 3: copy nearby code | No effect, removed |

## Notes

- Each result is a single run, and runs vary, so this is weak evidence.
- All four failures were mostly correct and missed one small detail.

## My own tasks

**stock_report:** predicted FAIL, got PASS. The agent first fixed only the commas, then found "Rs" by searching the full output for WARNING.
Ablation: 3/3 passed with rule 2 and 3/3 without it, so rule 2 was not the reason.
Cost: rule 2 made runs about 60% more expensive ($0.0126 vs $0.0078 on average), with no gain on this task.