# emr-contradiction-accumulator (EMR Contradiction Accumulator)

**emr-contradiction-accumulator** is an AI tool for tracking contradiction propagation paths in medical records. It not only detects contradictions in records but also quantifies their cumulative impact on diagnosis and treatment decisions.

## Core Features

- **Contradiction Detection**: Detects temporal, numerical, and logical contradictions
- **Propagation Path Tracking**: Constructs paths showing where contradictions start, how they propagate, and which decisions are affected
- **Risk Scoring**: Computes a comprehensive risk score from 0-10
- **CLI + Web Dual Mode**: Supports batch analysis and single-patient detailed viewing

## Project Structure

```
emr-contradiction-accumulator/
├── src/
│   ├── core/          # Core engine: detectors, path graph, risk scoring
│   ├── cli/           # CLI tool
│   ├── web/           # Web service
│   ├── models/        # Data models
│   ├── storage/       # Report storage
│   ├── config/        # Configuration management
│   ├── batch/         # Batch processing
│   ├── llm/           # LLM integration (optional)
│   └── utils/         # Utility functions
├── tests/             # Unit tests
├── templates/         # Web templates
├── static/            # Frontend resources
├── data/              # Example data
├── scripts/           # Demo scripts
└── docs/              # Documentation
```

## Quick Start

### Install Dependencies

```bash
pip install -r requirements.txt
```

### CLI Usage

```bash
# Analyze single file
python -m src.cli.main --input data/example_patient1.json --output report.json

# Batch analyze directory
python -m src.cli.main --input data/ --output reports/ --batch

# Show help
python -m src.cli.main --help
```

### CLI Commands

#### `analyze` Command

Analyze a single file or process a directory in batch mode.

**Parameters:**

| Parameter | Short | Description | Example |
|-----------|-------|-------------|---------|
| `--input` | `-i` | Input file or directory path (required) | `--input data/patient.json` |
| `--output` | `-o` | Output report path (required) | `--output report.json` |
| `--format` | `-f` | Output format: json/text/markdown | `--format markdown` |
| `--verbose` | `-v` | Verbose mode (show debug logs) | `--verbose` |
| `--batch` | `-b` | Batch mode (for directory) | `--batch` |

**Usage Examples:**

```bash
# Analyze single file, JSON output
python -m src.cli.main --input data/patient.json --output report.json

# Analyze single file, Markdown output
python -m src.cli.main -i data/patient.json -o report.md -f markdown

# Batch analyze directory
python -m src.cli.main --input data/ --output reports/ --batch

# Verbose mode analysis
python -m src.cli.main --input data/patient.json --output report.json --verbose
```

#### `quick` Command

Quick analysis (default JSON output to stdout).

**Parameters:**

| Parameter | Short | Description | Example |
|-----------|-------|-------------|---------|
| `--input` | `-i` | Input file path (required) | `--input data/patient.json` |
| `--verbose` | `-v` | Verbose mode | `--verbose` |

**Usage Examples:**

```bash
# Quick analysis (output to terminal)
python -m src.cli.main quick --input data/patient.json

# Verbose mode quick analysis
python -m src.cli.main quick -i data/patient.json -v
```

#### `info` Command

Display tool information and feature descriptions.

```bash
python -m src.cli.main info
```

### Using Demo Scripts

The project provides two demo scripts:

```bash
# Single file analysis demo
python scripts/demo_single.py

# Batch analysis demo
python scripts/demo_batch.py
```

### Web Service

```bash
# Start server
uvicorn src.web.server:app --host 0.0.0.0 --port 8000

# Access web interface
open http://localhost:8000
```

## Contradiction Types

1. **Temporal Contradictions**: Inconsistency between chief complaint time and actual recorded time
   - Example: "Fever for 3 days" but "body temperature normal on day 1"

2. **Numerical Contradictions**: Numerical logic inconsistencies
   - Example: "Blood pressure 180/110" but "no increase in antihypertensive medication order"

3. **Logical Contradictions**: Mismatch between diagnosis-symptoms-examinations-treatment
   - Example: "Diagnosis: heart attack" but "no chest pain symptom" and "normal ECG"

## Technology Stack

- Python 3.10+
- FastAPI (Web)
- Click (CLI)
- pandas (Data processing)
- Jinja2 (Templates)

## API Documentation

See [docs/api.md](docs/api.md) for full API reference.

## Support Author

If you find this project helpful, feel free to buy me a coffee!

Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Coin | Address |
|------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
