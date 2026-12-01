# Codebase Analysis & Optimization Roadmap

This report summarizes **runtime profiling (`cProfile` + micro-benchmarks)**, **static code review**, and **JEPA structural auditing** for `pythonQEPest` (`v2.0.1`), tracking both completed improvements and remaining optimization opportunities.

---

## 1. Benchmark Summary

Measured on Python 3.12 (`N = 10,000` molecules for scoring; `N = 2,000` rows for GUI `DataManager` insertion):

| Workload | Baseline | Optimized | Speedup | Status |
| --- | ---: | ---: | ---: | --- |
| GUI `DataManager` bulk insert (`N = 2,000`) | `0.0891s` ($O(N^2)$) | `0.0010s` ($O(N)$) | **89×** | **Completed** (`v2.0.1`) |
| `QEPest.compute_params` (`N = 10,000`) | `0.3588s` (`27.9k mol/s`) | Precompiled pure Python: `0.0855s` (`117.0k mol/s`) | **4.2×** | Planned |
| `QEPest.compute_params` (`N = 10,000`) | `0.3588s` (`27.9k mol/s`) | Vectorized NumPy batch: `0.0123s` (`812.1k mol/s`) | **29.1×** | Planned |

### `cProfile` Breakdown (2,000 calls to `QEPest.compute_params`)
The current scoring engine executes **380,001 Python function calls** per 2,000 molecules (**190 calls per molecule**):

- `36,000` calls to `QEPestConfig.get_coefficients()` + `36,000` calls to `PestTypeCoefficient.as_set()` — linear list scan + fresh 6-tuple list allocation **18 times per molecule**
- `36,000` calls to `QEPest._log_compute_df()` + `36,000` calls to `Normaliser.norm()` + `36,000` calls to `compute_df()`
- `4,000` Pydantic `SchemaValidator.validate_python` calls + `2,000` `model_dump()` / `SchemaSerializer.to_python` calls
- `6,000` calls to `round_to_4digs()` performing string formatting (`f"{q:.4f}"`) followed by `float()` parsing

---

## 2. Completed Improvements (`v2.0.1`)

- **GUI `DataManager` $O(N^2) \to O(N)$:** Replaced per-row `entry not in lst` and `max(row[0] ...)` scans with $O(1)$ set tracking, a maintained `_next_file_id` counter, and `set`-based `remove_by_ids()` (**89× faster** at 2,000 rows).
- **GUI correctness & UX fixes:** Deduplicated `DataTree`/`ResultTree` into `BaseTree`, fixed `EntryPanel` integer `ID` validation & startup state, fixed `save_result()` and `copy_selected()` column alignment, synced `result_tree` edits by `ID`, added CSV loading + stale result clearing, guarded root shortcuts when typing inside `EntryPanel`, and fixed `#0` separator resizing.
- **Lean runtime dependencies:** Moved `ruff` into `[dependency-groups] dev` and `ttkbootstrap` into `[project.optional-dependencies] gui`, with lazy imports in `pythonQEPest/gui/elements/__init__.py`.
- **`compute_df` micro-optimization:** Computed `z = (x - b) / c` once per call (certified `CERTIFIED_SAFE` via `jepa_verify_refactor`).
- **JEPA structural health:** **0 duplicates**, **0 dead code candidates**, **0 hard import cycles**, and **0 lazy-coupling SCCs** across 58 indexed commits.

---

## 3. Remaining Optimization Solutions

### Solution 1 — Precompile Coefficients & Normalisers in `QEPest` (**4.2× speedup**, zero new dependencies)

**Problem (`pythonQEPest/core/qepest.py:56-92`, `config/qepest_config.py:13-20`):**
- `get_qex_values()` calls `self.config.get_coefficients(name)` inside the nested `for i in range(6): for name in names:` loop.
- `compute_params()` serializes the validated `QEPestInput` through `data_input.model_dump().values()` -> `list(...)` -> `get_values_from_line(...)`.

**Fix:** Precompile a flat per-pest tuple of `(a, b, inv_c, o, inv_norm)` once inside `initialise_config()`, and read `QEPestInput` attributes directly in `compute_params()`:

```python
# Inside QEPest.initialise_config()
self._compiled: list[
    tuple[str, tuple[tuple[float, float, float, float, float], ...]]
] = []
for pest in self.config.pest_types:
    coeffs = pest.coefficients.as_set()
    inv_norms = tuple(1.0 / m if m != 0 else 0.0 for m in pest.normaliser)
    compiled_rows = tuple(
        (a, b, 1.0 / c, o, inv_m)
        for (a, b, c, o), inv_m in zip(coeffs, inv_norms, strict=True)
    )
    self._compiled.append((f"qe_{pest.name}", compiled_rows))


# Inside QEPest.compute_params()
def compute_params(self, data_input: QEPestInput) -> QEPestOutput:
    descriptors = (
        data_input.mol_weight,
        data_input.log_p,
        data_input.hbond_acceptors,
        data_input.hbond_donors,
        data_input.rotatable_bonds,
        data_input.aromatic_rings,
    )
    qex = self.get_qex_values(descriptors)
    return QEPestOutput(data=qex, name=data_input.name)
```

---

### Solution 2 — Vectorized Batch Scoring API (**29.1× speedup**)

For large chemical libraries (10k–1M molecules), add an optional `compute_batch(descriptors)` method using NumPy `(N, P, 6)` tensor broadcasting:

```python
def compute_batch(self, descriptors: "np.ndarray") -> "np.ndarray":
    # descriptors: float64 array of shape (N, 6)
    # _a, _b, _c, _o, _m: pre-cached float64 arrays of shape (1, P, 6)
    z = (descriptors[:, None, :] - self._b) / self._c
    df = self._a * np.exp(-np.exp(-z) - z + 1.0) + self._o
    scores = np.exp(np.mean(np.log(df / self._m), axis=2))
    return np.round(np.nan_to_num(scores, nan=0.0), 4)
```

---

### Solution 3 — Stream Files & Cache RDKit Imports (`QEPestFileService`, `QEPestInput`)

- Stream input files line-by-line instead of calling `f.readlines()`.
- Read `self.qepest.qex.root` once per row instead of calling `model_dump()` twice.
- Cache the optional `rdkit` import once instead of importing inside `QEPestInput.from_smiles()` on every molecule.

---

## 4. Known Follow-Up Items

| Severity | Location | Issue | Recommended Fix |
| --- | --- | --- | --- |
| **High** | `dto/QEPestFile.py:27-31` | `set_defaults()` unconditionally overwrites `self.output_file`, ignoring explicit `-o / --output`. | Guard with `if self.output_file is None:` before deriving the default output path. |
| **Medium** | `services/QEPestFileService.py:70-75` | `_read_smiles_file()` does not catch `ValueError` (e.g., `math domain error` on very small molecules like benzene). | Catch `ValueError`, log the line index/SMILES, and either skip or set `self.error = True`. |
| **Medium** | `services/QEPestFileService.py:19-26,41-46` | `_write_txt_line()` / `_write_smiles_txt_line()` repeats the header line before every row. | Write the header once before the row loop (updating CLI contract tests accordingly). |
| **Low** | `dto/normalisation/Normaliser.py:9` | Off-by-one check `if descr > len(self.arr):` misses `descr == len(self.arr)`. | Change to `if descr < 0 or descr >= len(self.arr):`. |
| **Low** | `dto/QEPestInput.py:21`, `helpers/get_values_from_line.py:1` | Type hints allow `set`, which is unordered and non-subscriptable. | Narrow to `Sequence` (`list | tuple`). |
