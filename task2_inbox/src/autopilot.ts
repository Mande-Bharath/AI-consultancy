export type AutopilotOutcome = { sent: boolean; consecutive: number; reason: string };

export class Autopilot {
  private consecutive = 0;
  private enabled = false;

  constructor(private minConsecutive = 20, private editThreshold = 0.05) {}

  normalizeEditDistance(left: string, right: string): number {
    if (left === right) return 0;
    const shorter = left.length > right.length ? right : left;
    const longer = left.length > right.length ? left : right;
    if (longer.length === 0) return 0;
    let matches = 0;
    for (let index = 0; index < shorter.length; index++) {
      if (shorter[index] === longer[index]) matches++;
    }
    return 1 - matches / longer.length;
  }

  recordHumanOutcome(kind: string, original: string, sent: string, rating: number, confidence: number): void {
    const distance = this.normalizeEditDistance(original, sent);
    const forbidden = new Set(["refund", "complaint"]);
    if (forbidden.has(kind) || rating < 0 || confidence < 0.8 || distance > this.editThreshold) {
      this.enabled = false;
      this.consecutive = 0;
      return;
    }
    this.consecutive += 1;
    if (this.consecutive >= this.minConsecutive) this.enabled = true;
  }

  revoke(reason: string): void {
    this.enabled = false;
    this.consecutive = 0;
  }

  shouldSend(kind: string, confidence: number, injectionRisk: boolean, legalTopic: boolean): AutopilotOutcome {
    if (kind === "refund" || kind === "complaint") {
      return { sent: false, consecutive: this.consecutive, reason: "Sensitive kind is blocked" };
    }
    if (legalTopic) return { sent: false, consecutive: this.consecutive, reason: "Legal topics require a human" };
    if (injectionRisk) return { sent: false, consecutive: this.consecutive, reason: "Prompt injection risk" };
    if (confidence < 0.8) return { sent: false, consecutive: this.consecutive, reason: "Low confidence" };
    if (!this.enabled) return { sent: false, consecutive: this.consecutive, reason: "Minimum consecutive human sends not reached" };
    return { sent: true, consecutive: this.consecutive, reason: "Eligible" };
  }

  isEnabled(): boolean { return this.enabled; }
  getConsecutive(): number { return this.consecutive; }
}
