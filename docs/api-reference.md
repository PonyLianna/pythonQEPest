# API, CLI & GUI Reference

## 1. Python API

### Core Classes (`from pythonQEPest import ...`)

#### `QEPest(provider: ConfigProvider | None = None)`
The main scoring engine. Automatically loads default herbicide, insecticide, and fungicide parameters via `DefaultConfigProvider` when `provider` is omitted.

- `initialise_config(provider: ConfigProvider | None = None) -> None` — Loads a `QEPestConfig` from `provider` and initializes per-pest `Normaliser` instances.
- `get_names() -> list[str]` — Returns configured pest type names (default: `["herb", "insect", "fung"]`).
- `compute_params(data_input: QEPestInput) -> QEPestOutput` — Scores a single `QEPestInput` and returns a `QEPestOutput`.
- `get_qex_values(d: list[float]) -> QEPestData` — Scores a raw 6-element descriptor sequence `[MW, LogP, HBA, HBD, RB, arR]`.

```python
from pythonQEPest import QEPest, QEPestInput

model = QEPest()
mol = QEPestInput(
    name="mol1",
    mol_weight=240.2127,
    log_p=3.2392,
    hbond_acceptors=5,
    hbond_donors=1,
    rotatable_bonds=4,
    aromatic_rings=1,
)

out = model.compute_params(mol)
print(out.name)             # "mol1"
print(out.data.qe_herb)     # 0.8511
print(out.data.qe_insect)   # 0.5339
print(out.data.qe_fung)     # 0.6224
print(out.to_array())       # ["mol1", 0.8511, 0.5339, 0.6224]
```

#### `QEPestInput`
Validated Pydantic model holding a molecule name and its 6 descriptors:

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `name` | `str` | `""` | Molecule identifier |
| `mol_weight` | `float` | `0.0` | Molecular weight (g/mol) |
| `log_p` | `float` | `0.0` | Partition coefficient (LogP) |
| `hbond_acceptors` | `int` | `0` | Hydrogen bond acceptors |
| `hbond_donors` | `int` | `0` | Hydrogen bond donors |
| `rotatable_bonds` | `int` | `0` | Rotatable bonds |
| `aromatic_rings` | `int` | `0` | Aromatic rings |

Factory classmethods:
- `QEPestInput.from_array(data: list | tuple)` — Expects 7 elements `[name, mw, logp, hba, hbd, rb, arr]`.
- `QEPestInput.from_smiles(smiles: str, name: str = "")` — Computes descriptors from a SMILES string using optional `rdkit`. Raises `ValueError` on invalid SMILES.

```python
mol = QEPestInput.from_smiles("CC(=O)Oc1ccccc1C(=O)O", name="aspirin")
result = QEPest().compute_params(mol)
```

#### `QEPestOutput` & `QEPestData`
- `QEPestData` is a `RootModel[dict[str, float]]` supporting attribute access (`out.data.qe_herb`) and dictionary serialization (`out.data.model_dump()`). Missing attributes return `0.0`.
- `QEPestOutput(name=..., data=...)` exposes `.to_array()` returning `[name, *scores]`.

---

## 2. Custom Configuration & Providers

All built-in providers are exported from `pythonQEPest.providers`:

```python
from pythonQEPest.providers import (
    DefaultConfigProvider,
    JSONConfigProvider,
    TXTConfigProvider,
)
```

### Loading from JSON (`JSONConfigProvider`)

```json
{
  "herb": {
    "coefficients": [
      [70.77, 283.0, 84.97, -1.185],
      [93.81, 3.077, 1.434, 0.6164],
      [117.6, 2.409, 1.567, 7.155],
      [233.4, 0.4535, -1.48, 4.47],
      [84.7, 4.758, -2.423, 5.437],
      [301.8, 1.101, 0.8869, -22.81]
    ],
    "normaliser": [69.585, 94.423, 120.457, 228.159, 89.701, 276.963]
  }
}
```

```python
from pythonQEPest import QEPest
from pythonQEPest.config import ConfigProvider, QEPestConfig
from pythonQEPest.providers import JSONConfigProvider

class PathJSONProvider(ConfigProvider):
    def __init__(self, path: str):
        self.path = path

    def load(self) -> QEPestConfig:
        return JSONConfigProvider().load(self.path)

model = QEPest(provider=PathJSONProvider("my_config.json"))
```

### Loading from INI-like TXT (`TXTConfigProvider`)

```ini
[herb]
coefficients = 70.77, 283.0, 84.97, -1.185, 93.81, 3.077, 1.434, 0.6164, 117.6, 2.409, 1.567, 7.155, 233.4, 0.4535, -1.48, 4.47, 84.7, 4.758, -2.423, 5.437, 301.8, 1.101, 0.8869, -22.81
normaliser = 69.585, 94.423, 120.457, 228.159, 89.701, 276.963
```

```python
from pythonQEPest import QEPest
from pythonQEPest.providers import TXTConfigProvider

model = QEPest(provider=TXTConfigProvider("my_config.txt"))
```

---

## 3. Command-Line Interface (`pythonqepest`)

```bash
pythonqepest [OPTIONS]
# or
python -m pythonQEPest.main [OPTIONS]
```

| Flag | Default | Description |
| --- | --- | --- |
| `-i`, `--input` | `data.txt` | Input file path (tab-separated descriptors, or one SMILES per line with `--smiles`) |
| `-o`, `--output` | Derived from `--input` (`<stem>.out.txt` / `<stem>.out.json`) | Output file path *(Note: see known issue in [optimization-analysis.md](optimization-analysis.md#3-bugs--contract-mismatches-discovered) regarding `QEPestFile.set_defaults` overwriting explicit `-o`)* |
| `-f`, `--format` | `txt` | Output format: `txt` or `json` (NDJSON, one JSON object per line) |
| `--smiles` | `False` | Interpret input lines as SMILES strings (requires `rdkit` extra) |
| `-v`, `--version` | — | Print package version and exit |

### Examples

```bash
# Descriptor TSV input -> TXT output
pythonqepest -i molecules.txt -f txt

# Descriptor TSV input -> JSON lines output
pythonqepest -i molecules.txt -f json

# SMILES input -> JSON lines output (requires RDKit)
pythonqepest -i smiles.txt --smiles -f json
```

---

## 4. Environment Variables (Logging)

Configured via `.env` (loaded automatically by CLI and GUI) or process environment:

| Variable | Default | Description |
| --- | --- | --- |
| `APP_DEBUG_ENABLE` | `"true"` (`"false"` in `.env.example`) | Set to `"false"` to disable logger initialization |
| `LOG_LEVEL` | `"INFO"` | Logging level: `DEBUG`, `INFO`, `WARNING`, `ERROR` |
| `LOG_FILE_LOCATION` | `"logs/app.log"` | Rotating log file path (`1 MB` max size, `3` backups) |

---

## 5. Desktop GUI (`pythonqepest-gui`)

Launch with:

```bash
pythonqepest-gui
# or
python -m pythonQEPest.gui.gui
```

### Features & Shortcuts

| Shortcut / Interaction | Action |
| --- | --- |
| `Ctrl+O` | Load a tab-separated `.txt` / `.csv` file |
| `Ctrl+S` | Save computed results to `.txt` |
| `Ctrl+Z` | Undo last table mutation (up to 50 steps) |
| `Delete` | Delete selected rows from both input and result tables |
| `Ctrl+C` / `Ctrl+V` | Copy selected rows / paste 7-column TSV rows (requires `pyperclip` / `[gui]` extra) |
| Click column header | Sort table numerically/lexicographically and keep the paired table synchronized |
| Double-click column separator | Auto-resize column width to fit content |
| Right-click row | Open context menu (Copy, Edit, Paste, Delete) |
