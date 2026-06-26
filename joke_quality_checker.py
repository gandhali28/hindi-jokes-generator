import argparse
import json
import os

from dotenv import load_dotenv

from jokes_pipeline.stages.quality_stage import INPUT_FILE, MODEL_NAME, OUTPUT_FILE, run_quality_check


def main():
    parser = argparse.ArgumentParser(
        description="Score corrected Hindi jokes using gpt-4o-mini and filter by threshold."
    )
    parser.add_argument(
        "--threshold",
        type=int,
        default=8,
        help="Minimum score required for acceptance (1-10).",
    )
    parser.add_argument(
        "--max-jokes",
        type=int,
        default=0,
        help="Optional max number of jokes to process. 0 means all.",
    )
    args = parser.parse_args()

    threshold = max(1, min(10, args.threshold))

    load_dotenv(".env")
    openai_api_key = (os.getenv("OPENAI_API_KEY") or "").strip()
    if not openai_api_key:
        raise RuntimeError("Missing OPENAI_API_KEY in .env.")
    if not os.path.exists(INPUT_FILE):
        raise FileNotFoundError(f"Input file not found: {INPUT_FILE}")

    output = run_quality_check(
        api_key=openai_api_key,
        threshold=threshold,
        max_jokes=args.max_jokes,
    )

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print("\nDone.")
    print(f"Model: {MODEL_NAME}")
    print(f"Threshold: {threshold}")
    print(f"Accepted: {output['accepted_count']} | Rejected: {output['rejected_count']}")
    print(f"Saved: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
