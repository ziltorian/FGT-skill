# FGT v1.3.3 — assembly fit regression

Local patch from the exact v1.3.2 archive; no repository update. No real Shore Boat Garage artifact was provided. Two small synthetic, watertight STL part pairs reconstruct the reported dimensional failure modes. Tests measure actual reopened binary STL profile extrema, not the planned values, using the verified linear profiles of these fixtures. The visual review records in these tests exercise the evidence validator, not inspection of the user's real garage.

## Results

- Full `python -B -m unittest discover -s tests` run: **89 tests passed**, 8.430 s, observed final process exit 0 (no skips).
- Includes all 75 v1.3.2 tests and 14 new assembly-fit tests.
- Local skill frontmatter validation succeeded.
- Strict preflight (`--require-fit`) succeeded for complete fit specification, and still reports actual assembly fit NOT RUN. Missing fit specification blocks strict preflight without changing legacy structural validation.

| Reopened test geometry | ID / decomposition | Worst measured gap | Worst penetration | Worst protrusion | Assembly fit (10 mm limit) |
|---|---|---:|---:|---:|---|
| Gable and roof, same ridge but different slopes | PASS / PASS | 125.000 mm | 0 | 0 | FAIL |
| Wall and roof, flat too-high wall | PASS / PASS | 0 | 216.316 mm | 36.316 mm | FAIL |
| Correct common roof/support profile | PASS / PASS | ~0 | ~0 | 0 | PASS |

In the gable fixture both actual solids share the ridge anchor exactly. Point-only zero-distance evidence is NOT RUN, not PASS. Other regressions cover absent metrics and bounds, upper bound crossing tolerance, missing interface/interference coverage, actual interference FAIL, visual FAIL despite numeric fit PASS, stale evidence/geometry and unit changes, and reciprocal fit mismatch. CLI returns nonzero for detected defect and 0 for complete valid test evidence.

## Limitations

`audit_fit.py` validates the independent measurements and coverage, performs numerical comparisons and verifies artifact hashes. It is not a general mesh/CAD collision solver and does not independently assess the truth of textual evidence. Use the geometry tool to measure each actual artifact, and a real visual inspection. No proof of full real-asset acceptance was produced.

Run the new tests independently with:
```sh
python -B -m unittest discover -s tests -p test_assembly_fit.py -v
```

The accompanying measurements JSON records the three measured test cases.
