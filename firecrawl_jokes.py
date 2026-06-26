import json
import os

from dotenv import load_dotenv

from jokes_pipeline.stages.firecrawl_stage import build_payload, run_firecrawl_collection


def main():
    load_dotenv()
    api_key = (os.getenv("FIRECRAWL_API_KEY") or "").strip()
    if not api_key:
        raise RuntimeError("Missing FIRECRAWL_API_KEY. Add it to your environment or .env file.")

    category = input("Enter jokes category (e.g., dad jokes, office jokes): ").strip()
    if not category:
        raise ValueError("Category cannot be empty.")

    print("\nSearching for top 3 source URLs...")
    documents, client = run_firecrawl_collection(api_key=api_key, category=category)

    if not documents:
        print("No results found. Try a broader category/search criteria.")
        return

    print("\nSelect the final source page to scrape:")
    for idx, doc in enumerate(documents, start=1):
        print(f"{idx}. {doc.get('title', '(no title)')}")
        print(f"   {doc.get('url', '')}")

    selected = None
    use_list_choice = input("\nWould you like to select from these 3 sources? (yes/no): ").strip().lower()

    if use_list_choice in {"yes", "y"}:
        while selected is None:
            choice = input(f"\nEnter a number (1-{len(documents)}): ").strip()
            try:
                choice_idx = int(choice)
                if 1 <= choice_idx <= len(documents):
                    selected = documents[choice_idx - 1]
                else:
                    print("Invalid selection. Please choose a valid number from the list.")
            except ValueError:
                print("Invalid input. Please enter a number.")
    else:
        custom_url = input("\nEnter your own jokes page URL: ").strip()
        if not custom_url:
            print("No custom URL entered. Exiting.")
            return
        selected = {
            "title": "User provided URL",
            "url": custom_url,
        }

    url = selected.get("url", "")
    title = selected.get("title", "")

    if not url:
        print("Search result did not include a valid URL.")
        return

    print(f"Scraping URL: {url}")
    markdown_text = client.scrape_markdown(url)

    payload = build_payload(
        category=category,
        title=title,
        url=url,
        markdown_text=markdown_text,
    )

    output_path = "jokes_payload.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print(f"\nSaved JSON output to: {output_path}")
    print(f"Total candidates extracted: {len(payload['candidates'])}")


if __name__ == "__main__":
    main()
