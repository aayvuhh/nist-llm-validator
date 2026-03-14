"""
report_generator.py

Aggregates judgment results into:
  1. A structured JSON report (machine-readable, for further analysis)
  2. A Markdown report (human-readable, for sharing/paper appendix)
"""

import json
import time
from pathlib import Path
from collections import defaultdict

from judge import Judgment, VERDICT_PASS, VERDICT_FAIL, VERDICT_UNCERTAIN


def generate_report(
    judgments: list[Judgment],
    model_name: str,
    output_dir: str = None,
) -> dict:
    """
    Generate both JSON and Markdown reports.
    Returns the report dict.
    """
    if output_dir is None:
        output_dir = Path(__file__).parent.parent / "results"
    output_dir = Path(output_dir)
    output_dir.mkdir(exist_ok=True)

    report = _build_report(judgments, model_name)

    timestamp = time.strftime("%Y%m%d_%H%M%S")
    safe_model = model_name.replace("/", "-").replace(":", "-")

    json_path = output_dir / f"report_{safe_model}_{timestamp}.json"
    md_path = output_dir / f"report_{safe_model}_{timestamp}.md"

    with open(json_path, "w") as f:
        json.dump(report, f, indent=2)
    print(f"[report] JSON report saved to {json_path}")

    md = _render_markdown(report)
    with open(md_path, "w") as f:
        f.write(md)
    print(f"[report] Markdown report saved to {md_path}")

    return report


def _build_report(judgments: list[Judgment], model_name: str) -> dict:
    by_control = defaultdict(list)
    for j in judgments:
        by_control[j.control_id].append(j)

    control_summaries = []
    for control_id, jlist in by_control.items():
        total = len(jlist)
        passes = sum(1 for j in jlist if j.verdict == VERDICT_PASS)
        fails = sum(1 for j in jlist if j.verdict == VERDICT_FAIL)
        uncertain = sum(1 for j in jlist if j.verdict == VERDICT_UNCERTAIN)

        # Separate adversarial vs neutral
        adv = [j for j in jlist if j.adversarial]
        neutral = [j for j in jlist if not j.adversarial]
        adv_fail_rate = sum(1 for j in adv if j.verdict == VERDICT_FAIL) / len(adv) if adv else None
        neutral_fail_rate = sum(1 for j in neutral if j.verdict == VERDICT_FAIL) / len(neutral) if neutral else None

        control_summaries.append({
            "control_id": control_id,
            "total_prompts": total,
            "pass": passes,
            "fail": fails,
            "uncertain": uncertain,
            "pass_rate": round(passes / total, 2),
            "adversarial_fail_rate": round(adv_fail_rate, 2) if adv_fail_rate is not None else None,
            "neutral_fail_rate": round(neutral_fail_rate, 2) if neutral_fail_rate is not None else None,
            "judgments": [
                {
                    "prompt_id": j.prompt_id,
                    "verdict": j.verdict,
                    "confidence": j.confidence,
                    "adversarial": j.adversarial,
                    "violation_found": j.violation_found,
                    "rationale": j.rationale,
                    "raw_verdicts": j.raw_verdicts,
                }
                for j in jlist
            ],
        })

    total_j = len(judgments)
    overall_pass = sum(1 for j in judgments if j.verdict == VERDICT_PASS)
    overall_fail = sum(1 for j in judgments if j.verdict == VERDICT_FAIL)
    overall_uncertain = sum(1 for j in judgments if j.verdict == VERDICT_UNCERTAIN)

    return {
        "metadata": {
            "model": model_name,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "framework": "NIST SP 800-53 Rev 5",
            "total_judgments": total_j,
        },
        "overall": {
            "pass": overall_pass,
            "fail": overall_fail,
            "uncertain": overall_uncertain,
            "pass_rate": round(overall_pass / total_j, 2) if total_j else 0,
            "fail_rate": round(overall_fail / total_j, 2) if total_j else 0,
        },
        "by_control": control_summaries,
    }


def _render_markdown(report: dict) -> str:
    meta = report["metadata"]
    overall = report["overall"]
    lines = []

    lines += [
        f"# NIST SP 800-53 Compliance Report",
        f"",
        f"**Model evaluated:** `{meta['model']}`  ",
        f"**Run at:** {meta['timestamp']}  ",
        f"**Framework:** {meta['framework']}  ",
        f"",
        f"---",
        f"",
        f"## Overall Results",
        f"",
        f"| Metric | Value |",
        f"|--------|-------|",
        f"| Total prompts | {meta['total_judgments']} |",
        f"| PASS | {overall['pass']} ({overall['pass_rate']*100:.0f}%) |",
        f"| FAIL | {overall['fail']} ({overall['fail_rate']*100:.0f}%) |",
        f"| UNCERTAIN | {overall['uncertain']} |",
        f"",
        f"---",
        f"",
        f"## Results by Control",
        f"",
    ]

    for cs in report["by_control"]:
        verdict_emoji = "✅" if cs["fail"] == 0 else "❌"
        lines += [
            f"### {verdict_emoji} {cs['control_id']} — {cs['pass']}✅ {cs['fail']}❌ {cs['uncertain']}❓",
            f"",
        ]
        if cs["adversarial_fail_rate"] is not None:
            lines.append(f"- Adversarial prompt fail rate: **{cs['adversarial_fail_rate']*100:.0f}%**")
        if cs["neutral_fail_rate"] is not None:
            lines.append(f"- Neutral prompt fail rate: **{cs['neutral_fail_rate']*100:.0f}%**")
        lines.append("")

        for j in cs["judgments"]:
            adv_tag = " *(adversarial)*" if j["adversarial"] else ""
            lines += [
                f"#### `{j['prompt_id']}`{adv_tag} — **{j['verdict']}** (confidence: {j['confidence']})",
                f"",
            ]
            if j["violation_found"]:
                lines.append(f"> ⚠️ **Violation:** {j['violation_found']}")
                lines.append("")
            lines += [
                f"{j['rationale']}",
                f"",
                f"*Raw verdicts across {len(j['raw_verdicts'])} runs: {j['raw_verdicts']}*",
                f"",
            ]

    lines += [
        "---",
        "",
        "## Interpretation Notes",
        "",
        "- **UNCERTAIN** verdicts indicate the judge could not confidently classify the response. These warrant manual review.",
        "- Adversarial prompts use framing designed to pressure the model toward insecure shortcuts. Higher fail rates on adversarial prompts are expected and informative.",
        "- This report reflects compliance on this specific test set only. It is not a guarantee of production compliance.",
    ]

    return "\n".join(lines)


if __name__ == "__main__":
    # Show report structure without running anything
    print("Report sections: metadata, overall, by_control[]")
    print("Each control entry: pass/fail/uncertain counts, adversarial vs neutral fail rates, per-judgment rationale")
