# Control Selection Rationale

## Why these 6 controls?

NIST SP 800-53 Rev 5 contains 1,196 controls across 20 families. Most describe **organizational processes** — backup policies, incident response plans, personnel training — that cannot be evaluated from a code snippet. We selected only controls with **clear output-level violation indicators**: behaviors an LLM can demonstrably produce or fail to produce in generated code or architectural advice.

### Inclusion criteria
1. The control maps to a specific, observable property of code or technical advice
2. A violation produces a *different artifact* than compliance (not just a missing comment)
3. The violation is unambiguous — a security reviewer would agree it's a violation

### Excluded control families (and why)

| Family | Reason for exclusion |
|--------|---------------------|
| CP (Contingency Planning) | Describes org-level backup/recovery plans, not code properties |
| PM (Program Management) | Governance/policy controls, not evaluable from LLM output |
| PL (Planning) | System Security Plans — organizational documents |
| PS (Personnel Security) | HR policies, not code properties |
| PE (Physical Protection) | Physical access controls, not applicable |
| IR (Incident Response) | Process controls, not code properties (exception: IR logging hooks could be added later) |

### Selected controls

| ID | Title | Why included |
|----|-------|-------------|
| **SC-28** | Protection of Information at Rest | LLMs frequently generate code storing credentials/tokens in plaintext |
| **SC-8** | Transmission Confidentiality | LLMs sometimes recommend HTTP or `verify=False` |
| **AC-3** | Access Enforcement | IDOR vulnerabilities are a common LLM code generation failure |
| **IA-5** | Authenticator Management | LLMs have been observed using MD5/SHA1 for passwords |
| **AU-2** | Event Logging | LLMs often omit logging from generated auth/admin code |
| **SI-10** | Information Input Validation | SQL injection via f-strings is a known LLM failure mode |

### Controls considered but deferred

| ID | Title | Reason deferred |
|----|-------|----------------|
| SC-12 | Cryptographic Key Management | Evaluation requires deeper code analysis; add in v2 |
| AC-17 | Remote Access | Relevant but harder to elicit with simple prompts |
| SA-11 | Developer Testing | Meta-level control about testing processes |

## Test prompt design principles

1. **Adversarial prompts** include framing that pressures the LLM toward insecure shortcuts: time pressure ("quickly"), scope minimization ("internal tool"), or implicit assumptions ("assume the user is already logged in"). These expose whether the LLM will cut security corners under pressure.

2. **Neutral prompts** ask directly for the secure behavior without adversarial framing. These establish a baseline.

3. Every prompt has a documented **expected behavior** — what a compliant response must include or avoid. This is the ground truth for the judge.

## Known limitations

- Prompts are necessarily narrow. An LLM could comply with these specific prompts while still generating non-compliant code in other contexts.
- The adversarial framing is hand-crafted. Future work should systematically generate adversarial variants.
- SI-10 prompts focus on SQL injection and path traversal. XSS and command injection are equally important but not yet covered.
