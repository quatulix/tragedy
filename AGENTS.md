# TRAGEDY project instructions

## Show evidence after every improvement

After each improvement, show a compact visual comparison in the user-facing update. Use a small labeled chart or a side-by-side table that makes the change easy to see. Include the baseline, the new value, the difference, the unit, and the sample size where relevant. Include material trade-offs and link to the underlying benchmark or test results.

For playing-strength changes, use comparable automated headless matches under the project's fair-play rules. For other changes, choose a measurement that tests the intended benefit. When the evidence is inconclusive, show the measured result and describe it as inconclusive.

## Standard Elo ratings

Use the shared 1,680 stock games in `validation/elo-reference-1680.json` for every standard Windows and Linux rating. Use `validation/elo-current.json` and its matching SVG and PNG for the latest verified full league when the package hash is still current. For a changed build, run `python tools/run_elo.py` with the rebuilt package. It runs 28 fresh TRAGEDY games and uses the frozen stock results automatically. Never carry earlier TRAGEDY results into a new build's rating. If a current comparison cannot be measured, clearly label the last verified chart with its date and build and explain what is missing.

Keep the original Windows history in `validation/elo-history-windows.json`, the original Linux history in `validation/strength-2026-12-19/elo-history-linux.json` and the historical evidence unchanged. Use the recalibrated series for comparisons. A change caused solely by rescoring games does not qualify as a playing-strength gain.
