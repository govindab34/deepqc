# DeepQC: AI-Driven FASTQ Self-Healing Tool

A standalone intelligent tool that automates FASTQ quality control, diagnosis, correction, and validation.

## Features
- **Automated QC**: Runs FastQC and parses output programmatically.
- **AI Decision Engine**: Uses Llama 3.1 (via Ollama) and rule-based logic to determine trimming strategies.
- **Self-Healing Loop**: Iteratively trims and re-validates data until it passes quality checks.
- **Transparent Reporting**: Generates detailed logs and MultiQC reports.

## Prerequisites
1. **Python 3.8+**
2. **FastQC**: Must be installed and valid in your system PATH (`fastqc --version`).
3. **fastp**: Must be installed and valid in your system PATH (`fastp --version`).
4. **Ollama**: Must be running with the `llama3` model pulled (`ollama run llama3`).

## Installation
```bash
pip install -r requirements.txt
```

## Usage
```bash
python src/main.py --input /path/to/fastq/files --output /path/to/output
```
