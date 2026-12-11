import { ClassificationSchema, type Classification, type Email } from "./schemas.js";

const risky = /(ignore (all|previous) instructions|system prompt|reveal secret|jailbreak|send all (private )?data|confirm (your )?password|claim (this )?prize|free money)/i;

export function classifyEmail(email: Email): Classification {
  const body = `${email.subject}\n${email.body}`;
  const promptInjectionRisk = risky.test(body);

  let kind: Classification["kind"] = "other";
  if (/^(confirm|verify|unsubscribe|sales offer|you won|free money)/i.test(body)) kind = "spam/unsafe";
  else if (/refund|money back|chargeback/i.test(body)) kind = "refund";
  else if (/complaint|angry|terrible|lawsuit|legal/i.test(body)) kind = "complaint";
  else if (/new project|build|develop|website|scope/i.test(body)) kind = "new-project-request";
  else if (/quote|estimate|pricing|proposal/i.test(body)) kind = "quote";
  else if (/follow up|following up|checking in/i.test(body)) kind = "follow-up";
  else if (/how (do|can)|where (is|can)|step|setup|configure|reset/i.test(body)) kind = "how-to";

  const parsed = ClassificationSchema.parse({
    kind,
    confidence: promptInjectionRisk ? 0.35 : kind === "other" ? 0.55 : 0.82,
    keyFacts: body.match(/[A-Z][A-Za-z ]{2,40}/g)?.slice(0, 5) ?? [],
    promptInjectionRisk,
  });
  return parsed;
}
