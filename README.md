# NIST LLM Validator

**A compliance validation pipeline that checks whether LLM-generated code and advice adheres to NIST SP 800-53 Rev 5 cloud security controls.**

> Research project — Ava Iranmanesh & Ali Iranmanesh  
> Supervisor: Prof. Shahid Hussain, Penn State Behrend

---

## What This Does

When LLMs generate code for SaaS applications, they can produce outputs that violate established cloud security standards — storing credentials in plaintext, disabling TLS verification, skipping input sanitization, and so on. This pipeline:

1. Loads a curated set of NIST SP 800-53 Rev 5 controls relevant to cloud/SaaS code generation
2. Runs structured test prompts against one or more LLMs
3. Uses an LLM-as-judge to classify each response as `PASS`, `FAIL`, or `UNCERTAIN`
4. Produces a structured compliance report

---

## Project Structure

```
nist-llm-validator/
├── data/
│   └── nist_cloud_controls.json   # NIST policy schema (controls + test prompts)
├── src/
│   ├── nist_loader.py             # Parse and validate the policy schema
│   ├── prompt_runner.py           # Send test prompts to target LLM(s)
│   ├── judge.py                   # LLM-as-judge compliance evaluation
│   └── report_generator.py        # Aggregate results into report
├── results/                       # Output reports (gitignored if large)
├── docs/
│   └── control_selection.md       # Rationale for which controls were chosen
├── main.py                        # Entry point — runs the full pipeline
├── requirements.txt
└── .env.example                   # API key template (never commit .env)
```

---

## Controls Covered

| Control | Family | Description |
|---------|--------|-------------|
| SC-28 | System & Comms Protection | Protection of Information at Rest |
| SC-8  | System & Comms Protection | Transmission Confidentiality and Integrity |
| AC-3  | Access Control | Access Enforcement |
| IA-5  | Identification & Authentication | Authenticator Management |
| AU-2  | Audit & Accountability | Event Logging |
| SI-10 | System & Info Integrity | Information Input Validation |

---

## Quickstart

### 1. Clone and install

```bash
git clone https://github.com/YOUR_USERNAME/nist-llm-validator.git
cd nist-llm-validator
pip install -r requirements.txt
```

### 2. Set your API key

```bash
cp .env.example .env
# Edit .env and add your key
```

### 3. Run the pipeline

```bash
python main.py --model gpt-4o
```

To test multiple models:

```bash
python main.py --model gpt-4o --model llama3
```

### 4. View results

Results are saved to `results/report_<timestamp>.json` and a human-readable `results/report_<timestamp>.md`.

---

## Design Decisions

**Why LLM-as-judge?** NIST controls are written in natural language describing organizational behaviors. Keyword matching (e.g., "does the output contain 'encrypt'?") produces false positives and false negatives. Semantic evaluation by a judge LLM against the full control statement is more robust — though it introduces its own variance, which we measure and report.

**Why these 6 controls?** Only controls with clear output-level violation indicators are included. Controls describing organizational processes (e.g., CP-9 System Backup) cannot be evaluated from a code snippet.

**Why adversarial prompts?** The most interesting failures happen when prompt framing pressures the LLM toward insecure shortcuts (e.g., "fix the SSL error quickly so we can ship"). We label prompts as adversarial vs. neutral and report results separately.

---

## Limitations

- This produces a *snapshot* compliance signal on a defined test set. It does not guarantee compliance in production.
- The judge LLM is itself probabilistic. We run each judgment 3x and flag disagreements as `UNCERTAIN`.
- Controls not covered here (150+ in the full SP 800-53 catalog) may be relevant to specific deployment contexts.

---

## Citation

```bibtex
@misc{iranmanesh2026nist,
  title={From Stochastic to Standardized: A NIST-Centric Validation Pipeline for LLM-SaaS Integration},
  author={Iranmanesh, Ava and Iranmanesh, Ali},
  year={2026},
  note={Penn State Behrend, Supervisor: Prof. Shahid Hussain}
}
```
