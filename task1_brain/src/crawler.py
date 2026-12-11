import asyncio
import time
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser
from xml.etree import ElementTree

import httpx

from .images import describe_and_cache_images
from .parser import extract_image_urls, parse_article
from .retrieval import chunk_text, embed_text
from .store import ArticleStore


class PoliteCrawler:
    def __init__(
        self,
        store: ArticleStore,
        *,
        sitemap_url: str,
        user_agent: str = "AI-Tech-Consultant/1.0 (+local-capstone)",
        requests_per_second: float = 1.0,
        concurrency: int = 2,
    ) -> None:
        self.store = store
        self.sitemap_url = sitemap_url
        self.user_agent = user_agent
        self.requests_per_second = requests_per_second
        self.semaphore = asyncio.Semaphore(concurrency)
        self._last_request = 0.0

    async def _throttle(self) -> None:
        interval = 1.0 / self.requests_per_second
        async with asyncio.Lock():
            await asyncio.sleep(max(0.0, interval - (time.monotonic() - self._last_request)))
            self._last_request = time.monotonic()

    async def _get(self, client: httpx.AsyncClient, url: str) -> httpx.Response:
        await self._throttle()
        async with self.semaphore:
            for attempt in range(3):
                try:
                    response = await client.get(url)
                    response.raise_for_status()
                    return response
                except httpx.HTTPError:
                    if attempt == 2:
                        raise
                    await asyncio.sleep(2 ** attempt)
        raise RuntimeError("unreachable")

    async def read_sitemap(self, client: httpx.AsyncClient) -> list[str]:
        response = await self._get(client, self.sitemap_url)
        root = ElementTree.fromstring(response.content)
        urls: list[str] = []
        for element in root.iter():
            if element.tag.rsplit("}", 1)[-1] == "loc":
                urls.append(element.text.strip() if element.text else "")

        if root.tag.rsplit("}", 1)[-1] == "sitemapindex":
            nested: list[str] = []
            for sitemap_url in urls:
                nested.extend(await self.read_sitemap_url(client, sitemap_url))
            return nested
        return [url for url in urls if url]

    async def read_sitemap_url(self, client: httpx.AsyncClient, sitemap_url: str) -> list[str]:
        response = await self._get(client, sitemap_url)
        root = ElementTree.fromstring(response.content)
        return [
            element.text.strip()
            for element in root.iter()
            if element.tag.rsplit("}", 1)[-1] == "loc" and element.text
        ]

    async def allowed_by_robots(self, client: httpx.AsyncClient, base_url: str) -> bool:
        robots_url = urljoin(base_url, "/robots.txt")
        try:
            response = await client.get(robots_url)
            parser = RobotFileParser()
            parser.set_url(robots_url)
            parser.parse(response.text.splitlines())
            return parser.can_fetch(self.user_agent, base_url)
        except httpx.HTTPError:
            return True

    async def run(self) -> dict[str, int]:
        headers = {"User-Agent": self.user_agent}
        run_id = self.store.start_freshness_run()
        async with httpx.AsyncClient(headers=headers, timeout=20.0, follow_redirects=True) as client:
            urls = await self.read_sitemap(client)
            base = urls[0] if urls else self.sitemap_url
            if not await self.allowed_by_robots(client, base):
                self.store.finish_freshness_run(run_id, added=0, updated=0, removed=0, failed=0, status="blocked")
                return {"added": 0, "updated": 0, "removed": 0, "failed": 0, "blocked": 1}

            tasks = [self._fetch_article(client, url) for url in urls]
            results = await asyncio.gather(*tasks)
            counts = {"added": 0, "updated": 0, "unchanged": 0, "removed": 0, "failed": 0}
            for result in results:
                counts[result] += 1

            counts["removed"] = self.store.tombstone_missing(set(urls))
            self.store.finish_freshness_run(
                run_id,
                added=counts["added"],
                updated=counts["updated"],
                removed=counts["removed"],
                failed=counts["failed"],
                status="completed",
            )
            return counts

    async def _fetch_article(self, client: httpx.AsyncClient, url: str) -> str:
        self.store.set_checkpoint(url, "pending", 1)
        try:
            response = await self._get(client, url)
            title, category, folder, clean_text, last_modified = parse_article(response.text, url)
            change_type = self.store.upsert_article(
                url=url,
                title=title,
                clean_text=clean_text,
                category=category,
                folder=folder,
                last_modified=last_modified,
            )
            article_id = self.store.get_article_id(url)
            chunks = [(chunk, embed_text(chunk)) for chunk in chunk_text(clean_text)]
            self.store.replace_chunks(article_id, chunks)
            await describe_and_cache_images(
                client,
                self.store,
                article_id,
                extract_image_urls(response.text, url),
            )
            self.store.set_checkpoint(url, "done", 1)
            return change_type
        except (httpx.HTTPError, ValueError, RuntimeError) as error:
            attempts = 1
            self.store.set_checkpoint(url, "failed", attempts, str(error))
            return "failed"
