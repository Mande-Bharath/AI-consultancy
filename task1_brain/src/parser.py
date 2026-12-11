from datetime import datetime
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup


def extract_image_urls(html: str, article_url: str) -> list[str]:
    soup = BeautifulSoup(html, "lxml")
    urls: list[str] = []
    for image in soup.find_all("img"):
        source = image.get("src")
        if isinstance(source, str) and source:
            urls.append(source if source.startswith("http") else urljoin(article_url, source))
    return urls


def parse_article(html: str, url: str) -> tuple[str, str | None, str | None, str, str | None]:
    soup = BeautifulSoup(html, "lxml")

    title_tag = soup.find("h1") or soup.find("title")
    title = title_tag.get_text(" ", strip=True) if title_tag else urlparse(url).path.rstrip("/").split("/")[-1]

    breadcrumbs = soup.select('[class*="breadcrumb"] a, nav[aria-label*="readcrumb"] a')
    parts = [item.get_text(" ", strip=True) for item in breadcrumbs]

    for tag in soup.select("script, style, nav, footer, header, form"):
        tag.decompose()

    main = soup.find("main") or soup.find("article") or soup.find("body") or soup
    clean_text = " ".join(main.get_text(" ", strip=True).split())

    category = parts[-2] if len(parts) >= 2 else (parts[0] if parts else None)
    folder = parts[-1] if len(parts) >= 3 else None

    modified_tag = soup.find("meta", attrs={"property": "article:modified_time"})
    last_modified_value = modified_tag.get("content") if modified_tag else None
    last_modified = last_modified_value if isinstance(last_modified_value, str) else None
    if last_modified:
        try:
            datetime.fromisoformat(last_modified)
        except ValueError:
            last_modified = None

    return title, category, folder, clean_text, last_modified
