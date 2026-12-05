# Project Status

**Last commit:** `4e0dbc0` — complete implementation pushed

## Verified Working
- ✅ 137/137 tests across 18 test files pass (`pytest tests/ -v`)
- ✅ 5 experiments produce CSVs (`exp2` 9/9 `cost_match=True`, `exp4` 9/9 pass + heap timing)
- ✅ Challenge 1: 60/60 (100%) backtracking yield + invalid candidate rejection
- ✅ Challenge 2: presets diverge on 4 pairs, weight sweeps show route switches
- ✅ Challenge 3: top-k speedups 7–11× over full sort (`All correctness checks PASSED`)
- ✅ 3 circuits validate
- ✅ Human in-race controls complete: SPACE=nitro, R=skip pause, S=shortcut toggle, F=detour to fuel station
- ✅ Auto-refuel on station arrival (up to 40, capped at MAX_FUEL, 2s pause, AI parity)

## Still to Verify / Do
- ⏳ Run `python run.py` — interactive GUI smoke test
- ⏳ Write technical report (`report/technical_report.pdf`)
- ⏳ Package ZIP `24I-3043_24I-3180_24I-3150_SE-C.zip`
- ⏳ Viva prep

## Known Limitations (document in report)
- `find_dead_ends` uses reverse-reachability + cul-de-sac detection
- Quick Sort slower than Merge at n=10000 in CPython (function-call overhead)