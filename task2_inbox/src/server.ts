import { createServer, type IncomingMessage, type ServerResponse } from "node:http";
import { Autopilot } from "./autopilot.js";
import { LessonStore } from "./lessons.js";
import { OutcomeStore, FollowUpStore } from "./outcomes.js";
import { InboxPipeline, type DraftResult } from "./pipeline.js";
import { Task1Client } from "./task1Client.js";

const baseUrl = process.env.TASK1_BASE_URL ?? "http://localhost:8000";
const apiKey = process.env.TASK1_API_KEY ?? "";
const lessons = new LessonStore();
const outcomes = new OutcomeStore();
const followUps = new FollowUpStore();
const autopilot = new Autopilot(
  Number(process.env.TASK2_AUTOPILOT_MIN_CONSECUTIVE ?? 20),
  Number(process.env.TASK2_AUTOPILOT_EDIT_THRESHOLD ?? 0.05),
);
const pipeline = new InboxPipeline(new Task1Client(baseUrl, apiKey), lessons);
const drafts = new Map<string, DraftResult>();

async function readJson(request: IncomingMessage): Promise<unknown> {
  const chunks: Buffer[] = [];
  for await (const chunk of request) chunks.push(Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk));
  return JSON.parse(Buffer.concat(chunks).toString("utf8"));
}

function send(response: ServerResponse, status: number, value: unknown): void {
  response.writeHead(status, { "content-type": "application/json" });
  response.end(JSON.stringify(value));
}

async function serveUi(pathname: string, response: ServerResponse): Promise<void> {
  const title = pathname === "/lessons" ? "Learned lessons" : "Inbox Agent";
  response.writeHead(200, { "content-type": "text/html" });
  response.end(`<!doctype html><html><head><title>${title}</title></head><body style="font-family:sans-serif;max-width:900px;margin:40px auto"><h1>${title}</h1><a href="/">Inbox</a> · <a href="/lessons">Lessons</a><pre id="data">Loading...</pre><script>fetch(location.pathname==='/'?'/api/drafts':'/api/lessons').then(r=>r.json()).then(d=>document.querySelector('#data').textContent=JSON.stringify(d,null,2))</script></body></html>`);
}

export const server = createServer(async (request, response) => {
  try {
    const url = new URL(request.url ?? "/", "http://localhost");
    if (request.method === "GET" && (url.pathname === "/" || url.pathname === "/lessons")) {
      await serveUi(url.pathname, response);
      return;
    }
    if (request.method === "POST" && url.pathname === "/api/process") {
      const input = await readJson(request);
      const draft = await pipeline.process(input);
      drafts.set(draft.email.id, draft);
      send(response, 200, draft);
      return;
    }
    if (request.method === "GET" && url.pathname === "/api/drafts") {
      send(response, 200, [...drafts.values()]);
      return;
    }
    if (request.method === "POST" && url.pathname === "/api/outcome") {
      const body = await readJson(request) as { emailId: string; action: "send" | "edit" | "own"; rating: number; originalDraft: string; sentText: string };
      outcomes.record(body);
      const draft = drafts.get(body.emailId);
      if (draft) {
        autopilot.recordHumanOutcome(draft.kind, body.originalDraft, body.sentText, body.rating, draft.confidence);
        if (body.action === "edit") lessons.learnFromEdit(body.originalDraft, body.sentText);
      }
      send(response, 200, { recorded: true, autopilot: { enabled: autopilot.isEnabled(), consecutive: autopilot.getConsecutive() } });
      return;
    }
    if (request.method === "GET" && url.pathname === "/api/lessons") {
      send(response, 200, lessons.active());
      return;
    }
    if (request.method === "POST" && url.pathname.startsWith("/api/lessons/")) {
      const id = url.pathname.split("/").at(-1) ?? "";
      send(response, 200, { reverted: lessons.revert(id) });
      return;
    }
    if (request.method === "POST" && url.pathname === "/api/follow-up") {
      const body = await readJson(request) as { emailId: string; from: string; dueAt: string; reason: string };
      send(response, 200, followUps.schedule(body.emailId, body.from, body.dueAt, body.reason));
      return;
    }
    if (request.method === "GET" && url.pathname === "/api/follow-ups") {
      send(response, 200, followUps.all());
      return;
    }
    send(response, 404, { error: "Not found" });
  } catch (error) {
    send(response, 400, { error: error instanceof Error ? error.message : "Bad request" });
  }
});

const port = Number(process.env.TASK2_PORT ?? 3000);
server.listen(port, "0.0.0.0", () => console.log(`Inbox Agent listening on ${port}`));
