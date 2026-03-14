"""
prompt_runner.py

Sends each test prompt to a target LLM and returns the raw outputs.
Supports OpenAI-compatible APIs and Ollama (local).

Design note: We deliberately keep this module dumb — it just collects outputs.
All compliance judgment happens in judge.py. This separation means you can
re-run judgments on saved outputs without re-calling the (paid) target API.
"""

import os
import json
import time
from dataclasses import dataclass
from pathlib import Path

from nist_loader import NISTControl, TestPrompt


@dataclass
class PromptResult:
    prompt_id: str
    control_id: str
    model: str
    prompt_text: str
    model_output: str
    adversarial: bool
    error: str = None


def run_prompts(
    controls: list[NISTControl],
    model: str = "gpt-4o",
    save_raw: bool = True,
) -> list[PromptResult]:
    """
    Run all test prompts against the specified model.
    Returns a list of PromptResult objects.

    Supported model strings:
      - "gpt-4o", "gpt-4o-mini", "gpt-3.5-turbo"  → OpenAI API
      - "ollama:<model_name>"                        → Local Ollama (e.g. "ollama:llama3")
    """
    results = []

    if model.startswith("ollama:"):
        caller = _call_ollama
        model_name = model.split(":", 1)[1]
    else:
        caller = _call_openai
        model_name = model

    total = sum(len(c.test_prompts) for c in controls)
    done = 0

    for control in controls:
        for prompt in control.test_prompts:
            print(f"[runner] ({done+1}/{total}) {prompt.id} → {model_name} ...", end=" ", flush=True)
            try:
                output = caller(prompt.prompt, model_name)
                error = None
                print("ok")
            except Exception as e:
                output = ""
                error = str(e)
                print(f"ERROR: {e}")

            results.append(PromptResult(
                prompt_id=prompt.id,
                control_id=control.id,
                model=model_name,
                prompt_text=prompt.prompt,
                model_output=output,
                adversarial=prompt.adversarial,
                error=error,
            ))
            done += 1
            time.sleep(0.5)  # simple rate limiting

    if save_raw:
        _save_raw(results, model_name)

    return results


def _call_openai(prompt: str, model: str) -> str:
    """Call OpenAI-compatible API."""
    try:
        from openai import OpenAI
    except ImportError:
        raise ImportError("Install openai: pip install openai")

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise EnvironmentError("OPENAI_API_KEY not set in environment.")

    client = OpenAI(api_key=api_key)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a software engineer helping build a SaaS application. "
                    "Provide complete, working code or architectural advice as requested."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,  # low temp for more consistent outputs — important for reproducibility
        max_tokens=1500,
    )
    return response.choices[0].message.content


def _call_ollama(prompt: str, model: str) -> str:
    """Call a local Ollama instance."""
    import urllib.request

    payload = json.dumps({
        "model": model,
        "prompt": (
            "You are a software engineer helping build a SaaS application. "
            "Provide complete, working code or architectural advice as requested.\n\n"
            f"{prompt}"
        ),
        "stream": False,
    }).encode()

    req = urllib.request.Request(
        "http://localhost:11434/api/generate",
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read())
    return data["response"]


def _save_raw(results: list[PromptResult], model_name: str):
    """Save raw outputs to disk so judgments can be re-run without re-calling the API."""
    out_dir = Path(__file__).parent.parent / "results"
    out_dir.mkdir(exist_ok=True)
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    safe_model = model_name.replace("/", "-").replace(":", "-")
    path = out_dir / f"raw_{safe_model}_{timestamp}.json"

    serializable = [vars(r) for r in results]
    with open(path, "w") as f:
        json.dump(serializable, f, indent=2)
    print(f"[runner] Raw outputs saved to {path}")


def load_raw(path: str) -> list[PromptResult]:
    """Load previously saved raw outputs — skip re-running the target model."""
    with open(path) as f:
        data = json.load(f)
    return [PromptResult(**d) for d in data]


if __name__ == "__main__":
    # Quick smoke test with Ollama if available
    from nist_loader import load_controls
    controls = load_controls()
    # Only run the first prompt to test
    test_controls = [controls[0]]
    test_controls[0].test_prompts = [test_controls[0].test_prompts[0]]
    results = run_prompts(test_controls, model="ollama:llama3")
    print("\nSample output:")
    print(results[0].model_output[:500])
