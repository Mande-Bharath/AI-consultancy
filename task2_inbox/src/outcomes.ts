export type HumanOutcome = {
  emailId: string;
  action: "send" | "edit" | "own";
  rating: number;
  originalDraft: string;
  sentText: string;
};

export class OutcomeStore {
  private outcomes: HumanOutcome[] = [];

  record(outcome: HumanOutcome): void {
    this.outcomes.push(outcome);
  }

  all(): HumanOutcome[] {
    return [...this.outcomes];
  }
}

export type FollowUp = { emailId: string; from: string; dueAt: string; reason: string };

export class FollowUpStore {
  private followUps: FollowUp[] = [];

  schedule(emailId: string, from: string, dueAt: string, reason: string): FollowUp {
    const item = { emailId, from, dueAt, reason };
    this.followUps.push(item);
    return item;
  }

  all(): FollowUp[] { return [...this.followUps]; }
}
