import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from .agents import check_product_fit, clean_and_extract, estimate, review, write_proposal
from .chunker import chunk_transcript
from .exporter import export_docx, export_markdown, export_pdf
from .models import Scope, ScopeDiff
from .store import ScopeStore, diff_scopes

DB_PATH = os.getenv("TASK3_DB_PATH", "/tmp/task3_scope.sqlite")
EXPORT_DIR = os.getenv("TASK3_EXPORT_DIR", "/tmp/task3_exports")
store = ScopeStore(DB_PATH)


class ApprovalRequest(BaseModel):
    scope_key: str = Field(min_length=1)
    version: int = Field(ge=1)
    approver: str = Field(min_length=1)


class ProcessRequest(BaseModel):
    transcript: str = Field(min_length=20)
    client: str = "Unknown client"
    scope_key: str | None = None


app = FastAPI(title="AI Tech Consultant — Scope Agent", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/process")
async def process(request: ProcessRequest) -> dict[str, object]:
    chunks = chunk_transcript(request.transcript)
    requirements = clean_and_extract(chunks)
    fits = await check_product_fit(requirements)
    tasks, assumptions, risks = estimate(requirements, fits)
    critic_notes = review(tasks)
    if critic_notes:
        risks.extend(critic_notes)
    proposal = write_proposal(request.client, requirements, tasks, assumptions, risks)

    scope = Scope(
        client=request.client,
        requirements=requirements,
        product_fits=fits,
        tasks=tasks,
        assumptions=assumptions,
        risks=risks,
        proposal=proposal,
    )

    scope_key = request.scope_key or f"{request.client.lower().replace(' ', '-')}-scope"
    previous = store.get_latest(scope_key)
    diff: ScopeDiff | None = diff_scopes(previous, scope) if previous else None
    scope_id, metadata = store.save(scope_key, scope)

    return {
        "scope_id": scope_id,
        "scope_key": scope_key,
        "version": metadata["version"],
        "status": "draft",
        "scope": scope.model_dump(),
        "diff": diff.model_dump() if diff else None,
        "approval_required": True,
    }


@app.post("/approve")
def approve(request: ApprovalRequest) -> dict[str, object]:
    try:
        return store.approve(request.scope_key, request.version, request.approver)
    except KeyError:
        raise HTTPException(status_code=404, detail="Scope version not found")


@app.get("/scopes/{scope_key}")
def get_scope(scope_key: str) -> dict[str, object]:
    scope = store.get_latest(scope_key)
    if scope is None:
        raise HTTPException(status_code=404, detail="Scope not found")
    return scope.model_dump()


@app.post("/scopes/{scope_key}/v{version}/exports")
def exports(scope_key: str, version: int) -> dict[str, str]:
    scope = store.get_version(scope_key, version)
    if scope is None:
        raise HTTPException(status_code=404, detail="Scope not found")
    output_dir = str(Path(EXPORT_DIR) / scope_key / f"v{version}")
    return {
        "markdown": export_markdown(scope, output_dir),
        "docx": export_docx(scope, output_dir),
        "pdf": export_pdf(scope, output_dir),
    }


@app.get("/ui", response_class=HTMLResponse)
def ui() -> str:
    return """<!doctype html><html><body style='font-family:sans-serif;max-width:900px;margin:40px auto'>
    <h1>Meeting-to-Scope Agent</h1><textarea id='t' rows='12' style='width:100%' placeholder='Paste transcript'></textarea>
    <br><input id='client' value='Unknown client'><button onclick='processScope()'>Create scope</button><pre id='out'></pre>
    <script>async function processScope(){const body={transcript:document.querySelector('#t').value,client:document.querySelector('#client').value};const r=await fetch('/process',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(body)});document.querySelector('#out').textContent=JSON.stringify(await r.json(),null,2)}</script>
    </body></html>"""
