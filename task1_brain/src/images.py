import base64
import hashlib
import os

import anthropic
import httpx

from .store import ArticleStore


async def describe_and_cache_images(
    client: httpx.AsyncClient,
    store: ArticleStore,
    article_id: int,
    image_urls: list[str],
) -> int:
    api_key = os.getenv("ANTHROPIC_API_KEY")
    described = 0

    for position, image_url in enumerate(image_urls, start=1):
        try:
            response = await client.get(image_url)
            response.raise_for_status()
            image_hash = hashlib.sha256(response.content).hexdigest()

            with store.connection() as connection:
                cached = connection.execute(
                    "SELECT description FROM images WHERE image_hash = ? AND description IS NOT NULL LIMIT 1",
                    (image_hash,),
                ).fetchone()

            if cached:
                description = str(cached["description"])
            elif api_key:
                try:
                    vision = anthropic.AsyncAnthropic(api_key=api_key)
                    media_type = response.headers.get("content-type", "image/png")
                    message = await vision.messages.create(
                        model=os.getenv("CLAUDE_VISION_MODEL", "claude-sonnet-4-5"),
                        max_tokens=300,
                        messages=[{
                            "role": "user",
                            "content": [
                                {"type": "text", "text": "Describe what this screenshot shows. Include visible UI labels, settings, numbers, and the likely user action."},
                                {"type": "image", "source": {"type": "base64", "media_type": media_type, "data": base64.b64encode(response.content).decode("ascii")}},
                            ],
                        }],
                    )
                    description = "".join(block.text for block in message.content if block.type == "text")
                except anthropic.APIError:
                    description = "Screenshot unavailable for vision description; image source retained."
            else:
                description = "Screenshot; Claude vision API key not configured."

            if store.cache_image_description(
                article_id=article_id,
                source_url=image_url,
                image_hash=image_hash,
                position=position,
                description=description,
            ):
                described += 1
        except httpx.HTTPError:
            continue

    return described
