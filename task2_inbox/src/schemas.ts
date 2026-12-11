import { z } from "zod";

export const EmailKind = z.enum([
  "how-to", "new-project-request", "refund", "complaint", "quote",
  "follow-up", "spam/unsafe", "other",
]);

export const EmailSchema = z.object({
  id: z.string().min(1),
  from: z.string().email(),
  subject: z.string().max(300),
  body: z.string().min(1).max(50_000),
  receivedAt: z.string().datetime().optional(),
});

export const ClassificationSchema = z.object({
  kind: EmailKind,
  confidence: z.number().min(0).max(1),
  keyFacts: z.array(z.string()).max(20),
  promptInjectionRisk: z.boolean(),
});

export type Email = z.infer<typeof EmailSchema>;
export type EmailKind = z.infer<typeof EmailKind>;
export type Classification = z.infer<typeof ClassificationSchema>;
