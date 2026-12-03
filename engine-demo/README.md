# Classeur: demonstration engine

A compact, runnable version of the allocation engine behind Classeur. It is written from scratch for this public repository: the production code stays private, and all data here is synthetic.

```bash
pip install -e ".[dev]"
python -m classeur demo                                  # synthetic cohort → allocation.xlsx
python -m classeur generate cohort.xlsx --students 120   # write a template to fill in
python -m classeur allocate cohort.xlsx --classes 5 --prefix CM1 -o cm1.xlsx
python scripts/benchmark.py                              # random deal vs Classeur, 10 cohorts
pytest -q
```

## Layout

| Module | Role |
|---|---|
| `model.py` | `Student`, `Problem` (capacities, resolved WITH / WITHOUT / forbidden class), tolerant name matching |
| `cost.py` | `Weights` and the per-class cost function |
| `solver.py` | Greedy build ordered by difficulty → moves and swaps → best of N attempts; integrity checks |
| `report.py` | Yes/no checks a teacher can read, and the satisfaction rate |
| `excel.py` | Read the cohort workbook, write the review workbook |
| `generate.py` | Synthetic cohorts shaped like a real primary year group |

## Design choices

- **Cost decomposes by class.** Every criterion, including friend requests and pairs to keep apart, is a sum over classes. A move or swap therefore re-scores two classes, not the whole allocation. `test_class_costs_add_up_to_total` guards that property.
- **Hard rule, checked twice.** A forbidden class is filtered out of every placement, move and swap, and `check_integrity` verifies it again before a result is returned.
- **Reproducible.** `--seed` fixes every random choice, so the same input and seed give the same classes.
- **Two measures.** The *cost* compares allocations of the same cohort. The *satisfaction rate* (share of checks passed) is what staff read.

## Compared with production

| | Production | This demo |
|---|---|---|
| Criteria | ~20, including EAL / Transition class types, school assistants, English plans, new arrivals | 12 |
| Input | The school's own workbook layout | A simple template (`generate` writes one) |
| Interface | Flask web app, background worker, progress, stop | Command line |
| Evaluation | Full re-score after each move | Two-class re-score |
| Seed | Not recorded | Exposed and recorded |
