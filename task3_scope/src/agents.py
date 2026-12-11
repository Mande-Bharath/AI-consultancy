import os
import re
from collections.abc import Sequence

import httpx

from .models import ProductFit, Quote, Requirement, ScopeTask, TranscriptChunk


def clean_and_extract(chunks: Sequence[TranscriptChunk]) -> list[Requirement]:
    text = "\n".join(str(getattr(chunk, "text", chunk)) for chunk in chunks)
    requirements: list[Requirement] = []
    patterns = {
        "members": ("Member management", "members"),
        "domain": ("Custom domain setup", "domain"),
        "billing": ("Billing and subscriptions", "billing"),
        "mobile": ("Mobile-friendly website", "mobile"),
        "payment": ("Payment processing", "payment"),
        "email": ("Email notifications", "email"),
    }
    for index, (id_text, keyword) in enumerate(patterns.values(), start=1):
        if keyword in text.lower():
            quotes: list[Quote] = []
            for chunk in chunks:
                quotes.extend(getattr(chunk, "quotes", []))
            relevant = [quote for quote in quotes if keyword in quote.text.lower()]
            excluded = bool(relevant) and all(
                re.search(
                    r"\b(remove|not in scope|out of scope|defer|later phase|later quote)\b",
                    quote.text,
                    re.IGNORECASE,
                )
                for quote in relevant
            )
            requirements.append(
                Requirement(
                    id=f"REQ-{index:03d}",
                    summary=id_text,
                    quotes=relevant[:3],
                    scope_status="out_of_scope" if excluded else "in_scope",
                )
            )

    if not requirements:
        first_quotes: list[Quote] = []
        for chunk in chunks:
            first_quotes.extend(getattr(chunk, "quotes", [])[:2])
        requirements.append(Requirement(id="REQ-001", summary="Discovery and implementation", quotes=first_quotes[:3]))
    return requirements


async def check_product_fit(requirements: list[Requirement]) -> list[ProductFit]:
    base_url = os.getenv("TASK1_BASE_URL", "http://localhost:8000")
    api_key = os.getenv("TASK1_API_KEY", "")
    fits: list[ProductFit] = []
    async with httpx.AsyncClient(timeout=10.0) as client:
        for requirement in requirements:
            custom_code_needed = True
            existing_setting = "Needs technical discovery"
            try:
                response = await client.post(
                    f"{base_url}/search",
                    headers={"X-API-Key": api_key},
                    json={"query": requirement.summary, "limit": 3},
                )
                if response.status_code == 200:
                    results = response.json().get("results", [])
                    if results:
                        existing_setting = str(results[0].get("title", "Existing setting found"))
                        custom_code_needed = False
            except httpx.HTTPError:
                existing_setting = "Task 1 unavailable; use existing platform settings"
            fits.append(ProductFit(requirement_id=requirement.id, existing_setting=existing_setting, custom_code_needed=custom_code_needed))
    return fits


def estimate(requirements: list[Requirement], fits: list[ProductFit]) -> tuple[list[ScopeTask], list[str], list[str]]:
    tasks: list[ScopeTask] = []
    total_fit = {fit.requirement_id: fit for fit in fits}
    for requirement in requirements:
        if requirement.scope_status == "out_of_scope":
            continue
        fit = total_fit.get(requirement.id)
        if fit and not fit.custom_code_needed:
            hours = 4.0
            risks = ["Client admin setup may vary"]
        else:
            hours = 8.0
            risks = ["Custom implementation needs validation"]
        tasks.append(ScopeTask(id=f"TASK-{requirement.id[-3:]}", name=f"Implement: {requirement.summary}", hours=hours, assumptions=["One primary environment"], risks=risks))

    assumptions = ["One design review", "Client provides content and access", "One implementation environment"]
    risks = ["Third-party API changes", "Requirements may expand after launch"]
    return tasks, assumptions, risks


def review(tasks: list[ScopeTask]) -> list[str]:
    missing = []
    if not tasks:
        missing.append("No implementation tasks extracted")
    if sum(task.hours for task in tasks) > 80:
        missing.append("High effort: confirm scope before proposal")
    return missing


def write_proposal(client: str, requirements: list[Requirement], tasks: list[ScopeTask], assumptions: list[str], risks: list[str]) -> str:
    requirement_lines = "\n".join(f"- {requirement.summary}" for requirement in requirements)
    task_lines = "\n".join(f"- {task.name}: {task.hours:g} hours" for task in tasks)
    return f"# Scope of Work — {client}\n\n## Requirements\n{requirement_lines}\n\n## Tasks\n{task_lines}\n\n## Assumptions\n" + "\n".join(f"- {item}" for item in assumptions) + "\n\n## Risks\n" + "\n".join(f"- {item}" for item in risks)
