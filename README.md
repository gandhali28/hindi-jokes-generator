# Hindi Jokes Generator Pipeline

A multi-stage Python pipeline that collects English jokes from the web, filters them with LLM, generates culturally adapted Hindi jokes, improves grammar/script, and scores final output for quality.

## Pipeline Overview

```text
firecrawl_jokes.py
  -> jokes_payload.json
jokes_pipeline_llm.py
  -> jokes_list.json
Hindi_joke_generator.py
  -> hindi_jokes_output.json
Hindi_jokes_checker.py
  -> hindi_jokes_checked.json
joke_quality_checker.py
  -> final_jokes_scored.json
```

## Features

- Firecrawl-based joke source discovery and scraping
- OpenAI filtering of incomplete/noisy joke candidates
- Sarvam-based Hindi joke generation with async concurrency
- Sarvam-based Devanagari/grammar correction
- OpenAI quality scoring with accept/reject threshold

## Project Structure

```text
.
├── firecrawl_jokes.py
├── jokes_pipeline_llm.py
├── Hindi_joke_generator.py
├── Hindi_jokes_checker.py
├── joke_quality_checker.py
├── jokes_pipeline/
│   ├── clients/
│   ├── stages/
│   ├── utils/
│   └── schemas/
├── requirements.txt
├── .env.example
└── README.md
```

## Prerequisites

- Python 3.10+ recommended
- API keys:
  - `OPENAI_API_KEY`
  - `FIRECRAWL_API_KEY`
  - `SARVAM_API_KEY`

## Setup

1. Clone repository:

```bash
git clone <your-repo-url>
cd <repo-folder>
```

2. Create and activate virtual environment (recommended):

```bash
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Configure environment:

```bash
copy .env.example .env
```

Then edit `.env` and add your real API keys.

## Run Sequence (Exact Order)

Run these scripts one by one from project root:

```bash
python firecrawl_jokes.py
python jokes_pipeline_llm.py
python Hindi_joke_generator.py
python Hindi_jokes_checker.py
python joke_quality_checker.py
```

Optional quality threshold:

```bash
python joke_quality_checker.py --threshold 7
```

## Stage Details

| Step | Script | Input | Output | Model |
|---|---|---|---|---|
| 1 | `firecrawl_jokes.py` | category + selected URL | `jokes_payload.json` | Firecrawl |
| 2 | `jokes_pipeline_llm.py` | `jokes_payload.json` | `jokes_list.json` | `gpt-4o-mini` |
| 3 | `Hindi_joke_generator.py` | `jokes_list.json` | `hindi_jokes_output.json` | `sarvam-105b` |
| 4 | `Hindi_jokes_checker.py` | `hindi_jokes_output.json` | `hindi_jokes_checked.json` | `sarvam-105b` |
| 5 | `joke_quality_checker.py` | `hindi_jokes_checked.json` | `final_jokes_scored.json` | `gpt-4o-mini` |

## Security Notes

- Never commit `.env` or real API keys.
- `.gitignore` excludes secrets and generated JSON artifacts.
- Rotate keys if they were ever exposed in notebooks or chat logs.

## Troubleshooting

- **`Missing ... API key`**: verify `.env` exists and variable names are correct.
- **`jokes_pipeline_llm.py` JSON errors**: rerun stage; script includes JSON parse retry logic.
- **Low joke count after filtering**: expected when source page has noisy extraction; try a better jokes URL in step 1.
- **Sarvam slow on many jokes**: generation stage uses async concurrency with retries.

## License

Add your preferred license (MIT/Apache-2.0) before public release.
