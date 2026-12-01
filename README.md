# pythonQEPest

[![pythonQEPest](https://github.com/PonyLianna/pythonQEPest/actions/workflows/python-package.yml/badge.svg)](https://github.com/PonyLianna/pythonQEPest/actions/workflows/python-package.yml)
[![PyPI Version](https://img.shields.io/pypi/v/pythonQEPest)](https://pypi.org/project/pythonQEPest/)

Python implementation of **QEPest** (*Quantitative Estimation of Pesticide*), a tool for scoring molecules for herbicidal (**QEH**), insecticidal (**QEI**), and fungicidal (**QEF**) likeness using desirability functions.

- **Original publication:** [Avram et al., *J. Cheminform.* 2014, 6:42](https://jcheminf.biomedcentral.com/articles/10.1186/s13321-014-0042-6)
- **Original Java archive:** [Springer MediaObjects (13321_2014_42_MOESM2_ESM.zip)](https://static-content.springer.com/esm/art%3A10.1186%2Fs13321-014-0042-6/MediaObjects/13321_2014_42_MOESM2_ESM.zip)

---

## Features

- Compute QEH, QEI, and QEF pesticide-likeness scores from physicochemical descriptors or SMILES strings (via optional RDKit)
- Extensible configuration via `ConfigProvider` (`DefaultConfigProvider`, `JSONConfigProvider`, `TXTConfigProvider`)
- Command-line interface (`pythonqepest`) supporting TXT and JSON-lines output
- Desktop GUI (`pythonqepest-gui`) built with `ttkbootstrap` featuring inline editing, synchronized sorting, clipboard copy/paste, and 50-step undo

## Documentation

- [Architecture & Mathematical Model](docs/architecture.md)
- [API, CLI & GUI Reference](docs/api-reference.md)
- [Codebase Analysis & Optimization Solutions](docs/optimization-analysis.md)

---

## Installation

```bash
pip install pythonQEPest
```

### Optional Extras

```bash
# Clipboard support for the GUI (pyperclip)
pip install "pythonQEPest[gui]"

# SMILES-to-descriptor conversion (RDKit)
pip install "pythonQEPest[rdkit]"
```

### From Source (Poetry)

```bash
git clone https://github.com/PonyLianna/pythonQEPest.git
cd pythonQEPest
poetry install --extras "gui rdkit"
```

### Pre-built Windows Binaries

Download standalone executables from [GitHub Releases](https://github.com/PonyLianna/pythonQEPest/releases):

| Platform | Download |
| --- | --- |
| Windows CLI | [pythonQEPest-win64.exe](https://github.com/PonyLianna/pythonQEPest/releases/download/v2.0.0-alpha.5/pythonQEPest-2.0.0a5-win64.exe) |
| Windows GUI | [pythonQEPest-GUI-win64.exe](https://github.com/PonyLianna/pythonQEPest/releases/download/v2.0.0-alpha.5/pythonQEPest-GUI-2.0.0a5-win64.exe) |

---

## Quick Start

### Python API

```python
from pythonQEPest import QEPest, QEPestInput

qepest = QEPest()

inp = QEPestInput(
    name="mol1",
    mol_weight=240.2127,
    log_p=3.2392,
    hbond_acceptors=5,
    hbond_donors=1,
    rotatable_bonds=4,
    aromatic_rings=1,
)

result = qepest.compute_params(inp)

print(result.name)             # mol1
print(result.data.qe_herb)     # 0.8511
print(result.data.qe_insect)   # 0.5339
print(result.data.qe_fung)     # 0.6224
print(result.to_array())       # ['mol1', 0.8511, 0.5339, 0.6224]
```

Or directly from a SMILES string (requires `pythonQEPest[rdkit]`):

```python
inp = QEPestInput.from_smiles("CC(=O)Oc1ccccc1C(=O)O", name="aspirin")
result = qepest.compute_params(inp)
```

### CLI

```bash
pythonqepest -i data.txt -f txt
pythonqepest --input data.txt --format json
pythonqepest --input smiles.txt --smiles --format json
pythonqepest -v  # show version
```

### GUI

```bash
pythonqepest-gui
# or
python -m pythonQEPest.gui.gui
```

---

## Input Format

### Descriptor File (Tab-Separated)

| Column | Description |
| --- | --- |
| `Name` | Molecule identifier |
| `MW` | Molecular weight (g/mol) |
| `LogP` | Octanol-water partition coefficient |
| `HBA` | Number of hydrogen bond acceptors |
| `HBD` | Number of hydrogen bond donors |
| `RB` | Number of rotatable bonds |
| `arR` | Number of aromatic rings |

Example `data.txt`:

```tsv
Name	MW	LogP	HBA	HBD	RB	arR
mol1	240.2127	3.2392	5	1	4	1
mol2	249.091	3.0273	3	1	5	1
mol3	308.354	2.1086	1	0	7	1
```

### SMILES File (`--smiles`)

One SMILES string per line (blank lines are skipped):

```text
CC(=O)Oc1ccccc1C(=O)O
c1ccccc1
```

---

## Custom Configuration

Pass any `ConfigProvider` implementation to `QEPest(provider=...)`:

```python
from pythonQEPest import QEPest
from pythonQEPest.providers import TXTConfigProvider

qepest = QEPest(provider=TXTConfigProvider("custom_config.txt"))
```

See [docs/api-reference.md](docs/api-reference.md#2-custom-configuration--providers) for JSON, TXT, and custom provider formats.

---

## Development

### Run Tests & Coverage

```bash
poetry run pytest
poetry run pytest --cov=pythonQEPest
```

### Lint & Format

```bash
poetry run poe ruff_lint
poetry run poe ruff_format
```

### Build Standalone Executables

```bash
# CLI executable
poetry run poe build-simple

# GUI executable
poetry run poe build-gui
```
