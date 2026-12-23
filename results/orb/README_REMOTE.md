# ORB NDXUSD remote copy note

The report and summary tables here were generated from the full local run in the chat workspace.

The GitHub API commit used for this push cannot carry the large binary/source files in one payload. The complete snapshot (70 files, about 15 MB, including `python/orb/*.py`, all 12 PNG charts, trade logs, `all_tested_configs.csv` with all 100,000 rows, and Monte Carlo distributions) is in local commit `2cc7a63` on branch `orb-on-main` in workspace `/workspace/chats/80d171c908054aec41aca058`.

To regenerate every artifact from the repository data:

```bash
python3 -m python.orb.main all --source csv
```

This takes about 23 seconds and writes all CSVs, JSON files and PNG charts under `results/orb/`. The chart links inside `results/REPORT_ORB_NDXUSD.md` resolve in the full local snapshot, not in this partial GitHub copy.
