import argparse
import json
import os

from dotenv import load_dotenv

from jokes_pipeline.stages.hindi_generate_stage import (
    MAX_CONCURRENCY,
    MAX_RETRIES,
    MODEL_NAME,
    REQUEST_TIMEOUT_SECONDS,
    run_generation,
)


def main():
    parser = argparse.ArgumentParser(
        description="Generate Hindi jokes from jokes_list.json with single-call safety+style+generation."
    )
    parser.add_argument("--input", default="jokes_list.json", help="Path to jokes list JSON.")
    parser.add_argument("--output", default="hindi_jokes_output.json", help="Path to final output JSON.")
    parser.add_argument(
        "--max-jokes",
        type=int,
        default=0,
        help="Optional max number of jokes to process. 0 means all.",
    )
    args = parser.parse_args()

    load_dotenv(".env")
    sarvam_api_key = (os.getenv("SARVAM_API_KEY") or "").strip()
    if not sarvam_api_key:
        raise RuntimeError("Missing SARVAM_API_KEY in .env.")
    sarvam_api_url = (os.getenv("SARVAM_API_URL") or "https://api.sarvam.ai/v1/chat/completions").strip()

    if not os.path.exists(args.input):
        raise FileNotFoundError(f"Input file not found: {args.input}")

    output = run_generation(
        input_file=args.input,
        api_key=sarvam_api_key,
        api_url=sarvam_api_url,
        max_jokes=args.max_jokes,
    )

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print("\nDone.")
    print(f"Model: {MODEL_NAME}")
    print(
        f"Concurrency: {MAX_CONCURRENCY}, Timeout: {REQUEST_TIMEOUT_SECONDS}s, Retries: {MAX_RETRIES}"
    )
    print(f"Generated: {output['generated_count']} | Rejected: {output['rejected_count']}")
    print(f"Saved: {args.output}")


if __name__ == "__main__":
    main()
