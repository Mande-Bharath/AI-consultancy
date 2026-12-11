export type Lesson = {
  id: string;
  version: number;
  active: boolean;
  text: string;
  kind: "style" | "fact-correction";
};

export class LessonStore {
  private lessons = new Map<string, Lesson>();

  add(text: string, kind: Lesson["kind"]): Lesson {
    const id = crypto.randomUUID();
    const lesson: Lesson = { id, version: 1, active: true, text, kind };
    this.lessons.set(id, lesson);
    return lesson;
  }

  learnFromEdit(original: string, edited: string): Lesson[] {
    const created: Lesson[] = [];
    if (original !== edited) {
      if (/thank|please|kind regards/i.test(edited)) {
        created.push(this.add("Use warm wording, thanks, and a clear sign-off.", "style"));
      }
      if (original.length > edited.length) {
        created.push(this.add("Keep revised replies concise and remove unsupported detail.", "style"));
      }
    }
    return created;
  }

  active(): Lesson[] {
    return [...this.lessons.values()].filter((lesson) => lesson.active);
  }

  revert(id: string): boolean {
    const lesson = this.lessons.get(id);
    if (!lesson) return false;
    lesson.active = false;
    lesson.version += 1;
    return true;
  }
}
