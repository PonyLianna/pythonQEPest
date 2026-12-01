# Architecture & Mathematical Model

This document describes the internal architecture of **pythonQEPest**, its data flows across CLI, Python API, and GUI entry points, and the mathematical formulation underlying QEPest scoring.

---

## 1. High-Level Architecture

`pythonQEPest` is organized into focused layers separating scoring math, configuration loading, data transfer objects (DTOs), file orchestration, and user interfaces:

```mermaid
flowchart TD
    CLI["CLI (cli/cli.py)"] --> Service["File Service (services/QEPestFileService.py)"]
    GUI["Desktop GUI (gui/gui.py)"] --> Actions["GUI Actions (actions_crud, actions_other, action_clicks)"]
    Actions --> DM["DataManager Singleton (gui/utility/DataManager.py)"]
    Actions --> Core["Scoring Engine (core/qepest.py)"]
    API["Python API (pythonQEPest.__init__)"] --> Core
    Service --> Core
    Service --> DTO["DTOs (dto/)"]
    Core --> Config["Config Model (config/qepest_config.py)"]
    Core --> Helpers["Math & Parsing Helpers (helpers/)"]
    Core --> Normaliser["Normaliser (dto/normalisation/Normaliser.py)"]
    Providers["Config Providers (providers/)"] --> Config
    Config --> Defaults["Default Coefficients & Normalisers (config/)"]
```

### Package Layout

| Module / Package | Responsibility |
| --- | --- |
| `pythonQEPest/__init__.py` | Public top-level exports: `QEPest`, `QEPestInput`, `QEPestOutput`, `QEPestData`. |
| `pythonQEPest/core/` | `QEPestMeta` (ABC) and `QEPest`, the core desirability-function scoring engine. |
| `pythonQEPest/config/` | `QEPestConfig` Pydantic model, `ConfigProvider` ABC, and built-in default parameters (`qepest_default`, `normalise_default`). |
| `pythonQEPest/providers/` | Concrete configuration loaders: `DefaultConfigProvider`, `JSONConfigProvider`, `TXTConfigProvider`. |
| `pythonQEPest/dto/` | Validated Pydantic models (`QEPestInput`, `QEPestOutput`, `QEPestData`, `QEPestFile`, `PestTypeConfig`, `PestTypeCoefficient`) and `Normaliser`. |
| `pythonQEPest/services/` | `QEPestFileService`, coordinating descriptor/SMILES batch file reads and TXT/JSON writes. |
| `pythonQEPest/helpers/` | Pure helper functions (`compute_df`, `check_nan`, `round_to_4digs`, `get_values_from_line`, `get_num_of_cols`, `norm`). |
| `pythonQEPest/cli/` | `argparse`-based CLI (`pythonqepest`) and `main.py` wrapper for PyInstaller builds. |
| `pythonQEPest/gui/` | `ttkbootstrap` desktop application (`GUI`, `BaseTree`, `DataTree`, `ResultTree`, `EntryPanel`, `ButtonsFrame`, `Menu`, `DataManager`, and action handlers). |
| `pythonQEPest/logger.py` | Environment-driven logging setup with `RotatingFileHandler` + console output. |

---

## 2. Mathematical Formulation

QEPest implements the Quantitative Estimation of Pesticide-likeness introduced by Avram et al. (*J. Cheminform.*, 2014, 6:42).

Each molecule is represented by $N = 6$ physicochemical descriptors:

1. **MW** — Molecular weight (g/mol)
2. **LogP** — Octanol-water partition coefficient
3. **HBA** — Hydrogen bond acceptors
4. **HBD** — Hydrogen bond donors
5. **RB** — Rotatable bonds
6. **arR** — Aromatic rings

For each pesticide class $p \in \{\text{herb}, \text{insect}, \text{fung}\}$ and descriptor $i \in \{0, \dots, 5\}$ with fitted parameters $(a_{p,i}, b_{p,i}, c_{p,i}, o_{p,i})$ and normaliser $m_{p,i}$:

1. **Asymmetric double-exponential desirability function (`compute_df`)**:
   $$
   d_{p,i}(x_i) = a_{p,i} \cdot \exp\!\left(-\exp\!\left(-\frac{x_i - b_{p,i}}{c_{p,i}}\right) - \frac{x_i - b_{p,i}}{c_{p,i}} + 1\right) + o_{p,i}
   $$

2. **Normalisation (`Normaliser.norm`)**:
   $$
   \tilde{d}_{p,i}(x_i) = \frac{d_{p,i}(x_i)}{m_{p,i}}
   $$

3. **Geometric mean across descriptors (`QEPest.get_qex_values`)**:
   $$
   \text{QE}_p(\mathbf{x}) = \exp\!\left(\frac{1}{N} \sum_{i=0}^{N-1} \ln \tilde{d}_{p,i}(x_i)\right)
   $$

4. **Post-processing**:
   - Rounded to 4 decimal places (`round_to_4digs`).
   - Any `NaN` value is coerced to `0.0` (`check_nan`).
   - Returned inside `QEPestData` with keys `qe_<pest_name>` (by default: `qe_herb`, `qe_insect`, `qe_fung`).

---

## 3. Data Flows

### Descriptor Batch Flow (CLI)
1. `cli.main()` parses arguments, initializes `.env` and logging, and constructs `QEPestFileService(qepest=QEPest(), qepest_file=QEPestFile(...))`.
2. `QEPestFileService._read_descriptor_file()` validates column counts (`col_number == 7`), skips the header row, parses the 6 numeric descriptors via `get_values_from_line()`, and calls `qepest.get_qex_values()`.
3. Results are written to the output file in TXT or line-delimited JSON format.

### SMILES Flow (CLI / API)
1. `QEPestInput.from_smiles(smiles, name)` uses optional **RDKit** (`Chem.MolFromSmiles` + `Descriptors`) to compute `ExactMolWt`, `MolLogP`, `NumHAcceptors`, `NumHDonors`, `NumRotatableBonds`, and `NumAromaticRings`.
2. Invalid SMILES raise `ValueError`. If RDKit is not installed, `from_smiles()` logs a warning and returns a zero-initialized `QEPestInput` (which `QEPestFileService._process_smiles_line()` detects and turns into a `RuntimeError`).

### Desktop GUI Flow
1. `GUI` initializes `ttkbootstrap.Window(themename="superhero")` with side-by-side `DataTree` and `ResultTree` widgets (both inheriting from `BaseTree`), an inline `EntryPanel`, a toolbar (`ButtonsFrame`), and a right-click context `Menu`.
2. All tabular state and a 50-step undo stack are coordinated through the `DataManager` singleton (`DataManagerMeta`).
3. Clicking **Process Data** iterates over `DataManager.file_data`, converts each row via `QEPestInput.from_array()`, scores it via `QEPest.compute_params()`, and populates `ResultTree`.
