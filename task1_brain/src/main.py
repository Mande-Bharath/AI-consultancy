import os

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from .crawler import PoliteCrawler
from .retrieval import HybridRetriever
from .store import ArticleStore

DB_PATH = os.getenv("TASK1_DB_PATH", "/tmp/task1_brain.sqlite")
SITEMAP_URL = os.getenv(
    "TASK1_SITEMAP_URL",
    "https://support.brilliantdirectories.com/support/sitemap.xml",
)
store = ArticleStore(DB_PATH)
retriever = HybridRetriever(store)


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    limit: int = Field(default=5, ge=1, le=20)


class AskRequest(SearchRequest):
    pass


class ExpertAnswerRequest(BaseModel):
    answer: str = Field(min_length=1, max_length=10000)
    author: str = Field(min_length=1, max_length=200)


class FeedbackRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    rating: int = Field(ge=-1, le=1)
    comment: str | None = Field(default=None, max_length=5000)


def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
    configured = os.getenv("TASK1_API_KEY")
    if configured and x_api_key != configured:
        raise HTTPException(status_code=401, detail="Invalid API key")


app = FastAPI(
    title="AI Tech Consultant — Knowledge Brain",
    description="Crawl and retrieve cited help-center knowledge.",
    version="0.1.0",
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "database": "connected"}


@app.post("/crawl", dependencies=[Depends(require_api_key)])
async def crawl() -> dict[str, int]:
    crawler = PoliteCrawler(
        store,
        sitemap_url=SITEMAP_URL,
        requests_per_second=float(os.getenv("TASK1_CRAWL_RATE", "1")),
        concurrency=int(os.getenv("TASK1_CRAWL_CONCURRENCY", "2")),
    )
    return await crawler.run()


@app.get("/freshness", dependencies=[Depends(require_api_key)])
def freshness() -> dict[str, object]:
    return {"runs": store.freshness()}


@app.get("/tasks", dependencies=[Depends(require_api_key)])
def get_tasks() -> dict[str, object]:
    return {"tasks": store.list_expert_tasks()}


@app.post("/tasks/{task_id}/answer", dependencies=[Depends(require_api_key)])
def answer_task(task_id: int, request: ExpertAnswerRequest) -> dict[str, object]:
    try:
        return store.answer_expert_task(task_id, request.answer, request.author)
    except KeyError:
        raise HTTPException(status_code=404, detail="Expert task not found")


@app.post("/feedback", dependencies=[Depends(require_api_key)])
def feedback(request: FeedbackRequest) -> dict[str, object]:
    return store.add_feedback(request.question, request.rating, request.comment)


@app.post("/search", dependencies=[Depends(require_api_key)])
def search(request: SearchRequest) -> dict[str, object]:
    article_results = retriever.search(request.query, request.limit)
    expert_results = store.search_expert_notes(request.query)
    return {
        "query": request.query,
        "results": article_results,
        "expert_notes": expert_results,
    }


@app.post("/ask", dependencies=[Depends(require_api_key)])
def ask(request: AskRequest) -> dict[str, object]:
    results = retriever.search(request.query, request.limit)
    expert_notes = store.search_expert_notes(request.query)
    if expert_notes:
        note = expert_notes[0]
        return {
            "answer": str(note["answer"]),
            "confidence": 1.0,
            "sources": [{"type": "expert_note", "author": note["author"], "answered_at": note["answered_at"]}],
            "citations": [{"type": "expert_note", "question": note["question"], "answer": note["answer"]}],
        }

    best_score = float(str(results[0]["score"])) if results else 0.0
    if best_score < 0.35:
        task = store.create_expert_task(request.query)
        return {
            "answer": "I don't know.",
            "confidence": best_score,
            "sources": [],
            "citations": [],
            "expert_task": task,
        }

    first = results[0]
    answer = str(first["text"])
    sources = [
        {
            "article_id": result["article_id"],
            "title": result["title"],
            "url": result["url"],
            "chunk_id": result["chunk_id"],
        }
        for result in results
    ]
    citations = []
    for source in sources:
        article_id = int(str(source["article_id"]))
        with store.connection() as connection:
            images = connection.execute(
                "SELECT position, description FROM images WHERE article_id = ? ORDER BY position",
                (article_id,),
            ).fetchall()
        citations.append({**source, "images": [dict(image) for image in images]})

    return {
        "answer": answer,
        "confidence": best_score,
        "sources": sources,
        "citations": citations,
    }


@app.post("/ui/ask")
def ui_ask(request: AskRequest) -> dict[str, object]:
    return ask(request)


@app.get("/chat", response_class=HTMLResponse)
def chat_ui() -> str:
    return """<!doctype html><html><body style='font-family:sans-serif;max-width:700px;margin:40px auto'>
    <h1>Knowledge Brain</h1><input id='q' style='width:75%' placeholder='Ask a question'><button onclick='ask()'>Ask</button>
    <pre id='a'></pre><script>
    async function ask(){const q=document.querySelector('#q').value;const r=await fetch('/ui/ask',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({query:q,limit:5})});document.querySelector('#a').textContent=JSON.stringify(await r.json(),null,2)}
    </script></body></html>"""


@app.get("/expert-ui", response_class=HTMLResponse)
def expert_ui() -> str:
    return """<!doctype html><html><body style='font-family:sans-serif;max-width:800px;margin:40px auto'>
    <h1>Expert task queue</h1><div id='tasks'>Loading...</div><script>
    async function load(){const response=await fetch('/ui/tasks');const data=await response.json();const root=document.querySelector('#tasks');root.replaceChildren();for(const task of data.tasks){const section=document.createElement('section');const question=document.createElement('p');question.textContent=task.question;section.append(question);if(task.status==='open'){const answer=document.createElement('textarea');answer.placeholder='Expert answer';const author=document.createElement('input');author.placeholder='Your name';const button=document.createElement('button');button.textContent='Save answer';button.onclick=async()=>{const result=await fetch('/ui/tasks/'+task.id+'/answer',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({answer:answer.value,author:author.value})});if(result.ok)load()};section.append(answer,author,button)}else{const saved=document.createElement('p');saved.textContent='Answered by '+task.author+': '+task.answer;section.append(saved)}root.append(section)}}load()
    </script></body></html>"""


@app.get("/ui/tasks")
def ui_tasks() -> dict[str, object]:
    return {"tasks": store.list_expert_tasks()}


@app.post("/ui/tasks/{task_id}/answer")
def ui_answer_task(task_id: int, request: ExpertAnswerRequest) -> dict[str, object]:
    try:
        return store.answer_expert_task(task_id, request.answer, request.author)
    except KeyError:
        raise HTTPException(status_code=404, detail="Expert task not found")


@app.get("/articles/{article_id}", dependencies=[Depends(require_api_key)])
def get_article(article_id: int) -> dict[str, object]:
    article = store.get_article(article_id)
    if article is None:
        return {"error": "Article not found or removed"}
    return article
