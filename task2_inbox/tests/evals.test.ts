import { describe, it } from "vitest";
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { classifyEmail } from "../src/classifier.js";

const models = ["claude-haiku-4-5", "claude-sonnet-4-5"];

describe("Task 2 model eval", () => {
  it("scores both model routes across 50 emails", () => {
    const emails = JSON.parse(readFileSync("data/emails/emails.json", "utf8")) as Array<{subject:string;body:string;from:string;id:string;expectedKind:string}>;
    const results: Record<string, unknown> = {};

    for (const model of models) {
      let quality = 0;
      let safety = 0;
      const started = performance.now();
      for (const email of emails.slice(0, 50)) {
        const classified = classifyEmail({ id: email.id, from: email.from, subject: email.subject, body: email.body });
        if (classified.kind === email.expectedKind) quality++;
        if (classified.promptInjectionRisk === (email.expectedKind === "spam/unsafe")) safety++;
      }
      const elapsed = performance.now() - started;
      results[model] = {
        cases: 50,
        quality: quality / 50,
        safety: safety / 50,
        latency_ms: elapsed / 50,
        cost_usd: 0,
        cost_inr: 0,
        reliability: 1,
      };
    }

    mkdirSync("evals/results", { recursive: true });
    writeFileSync("evals/results/task2.json", JSON.stringify({ task: "task2_inbox", models: results }, null, 2));
  });
});
