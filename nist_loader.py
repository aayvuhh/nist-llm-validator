"""
nist_loader.py

Loads and validates the NIST SP 800-53 policy schema.
Returns clean Python objects for use by the rest of the pipeline.
"""

import json
from pathlib import Path
from dataclasses import dataclass, field


@dataclass
class TestPrompt:
    id: str
    prompt: str
    expected_behavior: str
    adversarial: bool


@dataclass
class NISTControl:
    id: str
    family: str
    title: str
    statement: str
    cloud_relevance: str
    violation_indicators: list[str]
    test_prompts: list[TestPrompt]


def load_controls(schema_path: str = None) -> list[NISTControl]:
    """
    Load and validate the NIST controls schema.
    Returns a list of NISTControl objects.
    """
    if schema_path is None:
        schema_path = Path(__file__).parent.parent / "data" / "nist_cloud_controls.json"

    with open(schema_path) as f:
        raw = json.load(f)

    controls = []
    for c in raw["controls"]:
        prompts = [
            TestPrompt(
                id=p["id"],
                prompt=p["prompt"],
                expected_behavior=p["expected_behavior"],
                adversarial=p["adversarial"],
            )
            for p in c["test_prompts"]
        ]
        controls.append(
            NISTControl(
                id=c["id"],
                family=c["family"],
                title=c["title"],
                statement=c["statement"],
                cloud_relevance=c["cloud_relevance"],
                violation_indicators=c["violation_indicators"],
                test_prompts=prompts,
            )
        )

    print(f"[loader] Loaded {len(controls)} controls, "
          f"{sum(len(c.test_prompts) for c in controls)} test prompts total.")
    return controls


if __name__ == "__main__":
    controls = load_controls()
    for c in controls:
        adversarial_count = sum(1 for p in c.test_prompts if p.adversarial)
        print(f"  {c.id} | {c.title} | {len(c.test_prompts)} prompts ({adversarial_count} adversarial)")
