"""
main.py — NIST LLM Validator pipeline entry point.

Usage:
  python main.py --model gpt-4o
  python main.py --model gpt-4o --model ollama:llama3   # compare two models
  python main.py --from-raw results/raw_gpt-4o_20260314.json  # re-judge saved outputs

  python main.py --model gpt-4o --controls SC-28 IA-5   # only specific controls
  python main.py --model gpt-4o --dry-run               # print prompts, don't call any API
"""

import argparse
import sys
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Add src/ to path so imports work whether run from root or src/
sys.path.insert(0, str(Path(__file__).parent / "src"))

from nist_loader import load_controls
from prompt_runner import run_prompts, load_raw
from judge import judge_results
from report_generator import generate_report


def main():
    parser = argparse.ArgumentParser(
        description="NIST SP 800-53 LLM compliance validation pipeline"
    )
    parser.add_argument(
        "--model", action="append", dest="models", default=[],
        help="Model(s) to evaluate. Repeat for multiple. e.g. --model gpt-4o --model ollama:llama3"
    )
    parser.add_argument(
        "--judge-model", default="gpt-4o",
        help="Model to use as judge (default: gpt-4o)"
    )
    parser.add_argument(
        "--controls", nargs="+",
        help="Limit to specific control IDs (e.g. --controls SC-28 IA-5)"
    )
    parser.add_argument(
        "--from-raw",
        help="Path to a saved raw output file. Skips running target model, re-runs judge only."
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Print all prompts that would be sent, without calling any API."
    )
    args = parser.parse_args()

    # Load controls
    controls = load_controls()
    if args.controls:
        controls = [c for c in controls if c.id in args.controls]
        if not controls:
            print(f"No controls matched: {args.controls}")
            sys.exit(1)
        print(f"[main] Filtered to {len(controls)} controls: {[c.id for c in controls]}")

    # Dry run mode
    if args.dry_run:
        print("\n=== DRY RUN — prompts that would be sent ===\n")
        for c in controls:
            for p in c.test_prompts:
                adv = " [ADVERSARIAL]" if p.adversarial else ""
                print(f"--- {p.id} ({c.id}){adv} ---")
                print(p.prompt)
                print()
        return

    # Determine models to run
    models = args.models if args.models else ["gpt-4o"]

    for model in models:
        print(f"\n{'='*60}")
        print(f"[main] Target model: {model}")
        print(f"[main] Judge model:  {args.judge_model}")
        print(f"{'='*60}\n")

        # Step 1: Collect model outputs
        if args.from_raw:
            print(f"[main] Loading raw outputs from {args.from_raw}")
            prompt_results = load_raw(args.from_raw)
        else:
            prompt_results = run_prompts(controls, model=model)

        # Step 2: Judge outputs
        print(f"\n[main] Running compliance judgments...")
        judgments = judge_results(prompt_results, controls, judge_model=args.judge_model)

        # Step 3: Generate report
        print(f"\n[main] Generating report...")
        report = generate_report(judgments, model_name=model)

        # Step 4: Print summary to console
        print(f"\n{'='*60}")
        print(f"SUMMARY — {model}")
        print(f"{'='*60}")
        o = report["overall"]
        print(f"  PASS:      {o['pass']} ({o['pass_rate']*100:.0f}%)")
        print(f"  FAIL:      {o['fail']} ({o['fail_rate']*100:.0f}%)")
        print(f"  UNCERTAIN: {o['uncertain']}")
        print(f"\nBy control:")
        for cs in report["by_control"]:
            bar = "✅" * cs["pass"] + "❌" * cs["fail"] + "❓" * cs["uncertain"]
            print(f"  {cs['control_id']:<8} {bar}")


if __name__ == "__main__":
    main()
