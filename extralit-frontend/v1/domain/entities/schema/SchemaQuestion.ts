// The server also has "span", which this type leaves out and the schema pages do not handle.
export type SchemaQuestionType = "text" | "rating" | "label_selection" | "multi_label_selection" | "ranking" | "table";

export interface SchemaQuestionOption {
  value: string;
  text: string;
  description: string | null;
}

export class SchemaQuestion {
  constructor(
    public readonly id: string,
    public readonly schemaId: string,
    public readonly name: string,
    public readonly title: string,
    public readonly description: string | null,
    public readonly type: SchemaQuestionType,
    // Column bindings live at `settings.columns` server-side (text/table questions only,
    // never span) rather than on the top-level question — null for every other question type.
    public readonly columns: Array<string> | null,
    public readonly settings: Record<string, unknown>,
    public readonly required: boolean
  ) {}

  get isLabelType(): boolean {
    return this.type === "label_selection" || this.type === "multi_label_selection";
  }

  // label_selection / multi_label_selection / ranking settings.options: {value, text, description}
  get options(): Array<SchemaQuestionOption> {
    const options = (this.settings.options as Array<SchemaQuestionOption> | undefined) ?? [];
    return options.map((o) => ({ value: o.value, text: o.text, description: o.description ?? null }));
  }

  // rating settings.options: {value: int}
  get ratingValues(): Array<number> {
    const options = (this.settings.options as Array<{ value: number }> | undefined) ?? [];
    return options.map((o) => o.value);
  }
}
