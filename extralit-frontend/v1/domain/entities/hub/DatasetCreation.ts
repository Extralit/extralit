import { Field } from "../field/Field";
import type { Workspace } from "../workspace/Workspace";
import type { Subset } from "./Subset";

export class DatasetCreation {
  public selectedSubset: Subset;

  public readonly firstRecord: Record<string, unknown>;
  public workspace: Workspace;
  public importHistoryId?: string;

  constructor(
    public readonly repoId: string,
    public name: string,
    private readonly subset: Array<Subset>
  ) {
    this.selectedSubset = subset[0];
  }

  changeSubset(name: string) {
    this.selectedSubset = this.subset.find((s) => s.name === name);
  }

  get hasMoreThanOneSubset() {
    return this.subset.length > 1;
  }

  get subsets() {
    return this.subset.map((s) => s.name);
  }

  get fields() {
    return this.selectedSubset.fields;
  }

  get mappedFields() {
    return this.fields.filter((f) => f.type.value !== "no mapping" && f.name !== "id");
  }

  get questions() {
    return this.selectedSubset.questions;
  }

  get mappedQuestions() {
    return this.questions.filter((q) => q.column !== "no mapping");
  }

  get metadata() {
    return this.selectedSubset.metadata;
  }

  get columns() {
    return this.selectedSubset.columns;
  }

  get mappings() {
    const mappings: {
      fields: Array<{ source: string; target: string }>;
      metadata: Array<{ source: string; target: string }>;
      suggestions: Array<{ source: string; target: string }>;
      source_id?: string;
      target_id?: string;
    } = {
      fields: this.mappedFields.map((field) => ({
        source: field.name,
        target: field.name,
      })),
      metadata: this.metadata.map((metadata) => ({
        source: metadata.name,
        target: metadata.name,
      })),
      suggestions: this.mappedQuestions.map((question) => ({
        source: question.column,
        target: question.name,
      })),
    };

    if (this.importHistoryId) {
      mappings.source_id = `import:${this.importHistoryId}`;
    } else if (this.repoId && this.repoId !== "") {
      mappings.source_id = `hub:${this.repoId}`;
    }

    return mappings;
  }

  createFields(firstRawRecord: unknown): Array<Field> {
    return this.mappedFields.map((field) => {
      return new Field(field.name, field.name, field.title, this.name, field.required, field.settings, {
        fields: firstRawRecord,
      });
    });
  }

  get isValid(): boolean {
    return this.validate().question.length === 0;
  }

  validate(): Record<"question", Array<string>> {
    const validations: Record<"question", Array<string>> = {
      question: [],
    };

    if (this.questions.length === 0) {
      validations.question.push("datasetCreation.atLeastOneQuestion");
    }

    if (!this.questions.some((q) => q.required)) {
      validations.question.push("datasetCreation.atLeastOneRequired");
    }

    if (this.questions.some((q) => !q.isValid)) {
      validations.question.push("datasetCreation.hasInvalidQuestions");
    }

    return validations;
  }
}
