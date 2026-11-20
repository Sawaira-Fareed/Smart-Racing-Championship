# Project Status

**Last commit:** `4e0dbc0` — complete implementation pushed

## Verified Working
- ✅ 50/50 unit tests pass
- ✅ 5 experiments produce CSVs
- ✅ Challenge 2: presets diverge on 4 pairs, weight sweeps show route switches
- ✅ Challenge 3: top-k speedups 7–11× over full sort
- ✅ 3 circuits validate

## Still to Verify / Do
- ⏳ Run `python run.py` — **has not been confirmed working yet**
- ⏳ Verify Challenge 1 rejection output
- ⏳ Verify exp4 6/6 pass after backtracking patch
- ⏳ Write technical report
- ⏳ Package ZIP `24I-XXXX_24I-YYYY_24I-ZZZZ_Section.zip`
- ⏳ Viva prep

## Known Limitations (document in report)
- Backtracking generator has 0/N valid yield; hand-authored circuits used instead
- `find_dead_ends` uses reverse-reachability, narrower than spec's "must reverse"
- Quick Sort slower than Merge at n=10000 in CPython (function-call overhead)