export type AskResponse = {
  answer: string;
  confidence: number;
  sources: Array<{ article_id: number; title: string; url: string; chunk_id: number }>;
  citations: unknown[];
  expert_task?: unknown;
};

export class Task1Client {
  constructor(private baseUrl: string, private apiKey = "") {}

  async ask(query: string, limit = 5): Promise<AskResponse> {
    const response = await fetch(`${this.baseUrl}/ask`, {
      method: "POST",
      headers: {
        "content-type": "application/json",
        "x-api-key": this.apiKey,
      },
      body: JSON.stringify({ query, limit }),
    });
    if (!response.ok) throw new Error(`Task 1 ask failed: ${response.status}`);
    return await response.json() as AskResponse;
  }
}
