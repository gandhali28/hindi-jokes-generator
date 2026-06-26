import argparse
import json
import os

from dotenv import load_dotenv

from jokes_pipeline.stages.hindi_check_stage import INPUT_FILE, MODEL_NAME, OUTPUT_FILE, run_checker


def main():
    parser = argparse.ArgumentParser(
        description="Convert generated Hindi jokes to Devanagari and improve grammar using Sarvam."
    )
    parser.add_argument(
        "--max-jokes",
        type=int,
        default=0,
        help="Optional max number of jokes to process. 0 means all.",
    )
    args = parser.parse_args()

    load_dotenv(".env")
    sarvam_api_key = (os.getenv("SARVAM_API_KEY") or "").strip()
    sarvam_api_url = (os.getenv("SARVAM_API_URL") or "https://api.sarvam.ai/v1/chat/completions").strip()

    if not sarvam_api_key:
        raise RuntimeError("Missing SARVAM_API_KEY in .env.")
    output = run_checker(
        api_key=sarvam_api_key,
        api_url=sarvam_api_url,
        max_jokes=args.max_jokes,
    )

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print("\nDone.")
    print(f"Corrected jokes: {output['corrected_count']}")
    print(f"Saved: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
