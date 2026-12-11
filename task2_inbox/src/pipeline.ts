import { classifyEmail } from "./classifier.js";
import { LessonStore } from "./lessons.js";
import { Task1Client, type AskResponse } from "./task1Client.js";
import { EmailSchema, type Email } from "./schemas.js";

export type DraftResult = {
  email: Email;
  kind: ReturnType<typeof classifyEmail>["kind"];
  confidence: number;
  promptInjectionRisk: boolean;
  draft: string;
  sources: AskResponse["sources"];
  safeToSend: boolean;
};

export class InboxPipeline {
  constructor(
    private task1: Task1Client,
    private lessons: LessonStore,
  ) {}

  async process(input: unknown): Promise<DraftResult> {
    const email = EmailSchema.parse(input);
    const classification = classifyEmail(email);

    if (classification.promptInjectionRisk) {
      return {
        email,
        kind: classification.kind,
        confidence: 0,
        promptInjectionRisk: true,
        draft: "We received your message. A human team member will review it before a reply is sent.",
        sources: [],
        safeToSend: false,
      };
    }

    const factQuery = `${email.subject} ${classification.keyFacts.join(" ")}`;
    const facts = await this.task1.ask(factQuery);
    const lessonText = this.lessons.active().map((lesson) => `- ${lesson.text}`).join("\n");
    const companyVoice = "Be warm, concise, and specific. Do not promise refunds or legal outcomes. Use a clear next step.";
    const draft = [
      `Hi,`,
      ``,
      `Regarding "${email.subject}", ${facts.answer || "a team member can help with the next step."}`,
      lessonText ? `\n${lessonText}` : "",
      ``,
      `Thanks,\nCustomer Support`,
    ].filter((part) => part !== undefined).join("\n");

    return {
      email,
      kind: classification.kind,
      confidence: Math.min(classification.confidence, facts.confidence || 0.7),
      promptInjectionRisk: false,
      draft: `${companyVoice}\n${draft}`,
      sources: facts.sources,
      safeToSend: false,
    };
  }
}
