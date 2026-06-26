from firecrawl import FirecrawlApp


class FirecrawlClient:
    def __init__(self, api_key: str):
        self.app = FirecrawlApp(api_key=api_key)

    def search(self, query: str, limit: int = 3):
        return self.app.search(query=query, limit=limit)

    def scrape_markdown(self, url: str) -> str:
        page = self.app.scrape(url, formats=["markdown"])
        return getattr(page, "markdown", "") or ""

