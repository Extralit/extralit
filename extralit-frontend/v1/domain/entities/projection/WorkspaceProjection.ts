export interface ProjectionColumn {
  name: string; // flat "Dataset.question" / "Dataset.question.subcol"
  datasetId: string;
  datasetName: string;
  questionName: string;
  subColumn: string | null;
  dtype: string;
}

export interface ProjectionGridCell {
  value: unknown;
  source: "response" | "suggestion";
  recordId: string;
  agent: string | null;
  score: number | Array<number> | null;
}

export interface ProjectionGridRow {
  reference: string;
  rowIndex: number;
  cells: Record<string, ProjectionGridCell>;
}

export class WorkspaceProjection {
  constructor(
    public readonly columns: Array<ProjectionColumn>,
    public readonly rows: Array<ProjectionGridRow>,
    public readonly totalReferences: number
  ) {}
}
