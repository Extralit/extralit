import type { Schema } from "../entities/schema/Schema";
import type { SchemaVersion } from "../entities/schema/SchemaVersion";
import type { SchemaQuestion } from "../entities/schema/SchemaQuestion";
import type { ColumnMeta } from "../entities/schema/ColumnMeta";
import type { SchemaRepository } from "~/v1/infrastructure/repositories/SchemaRepository";

export interface SchemaSettings {
  schema: Schema;
  versions: Array<SchemaVersion>;
  questions: Array<SchemaQuestion>;
  // The current version's column manifest — sourced separately from `Field` rows since the
  // v1 fold moved it off `SchemaVersion` (see SchemaRepository.getColumns).
  columns: Array<ColumnMeta>;
}

export class GetSchemaSettingsUseCase {
  constructor(private readonly schemaRepository: SchemaRepository) {}

  async execute(schemaId: string): Promise<SchemaSettings> {
    const [schema, versions, questions, columns] = await Promise.all([
      this.schemaRepository.getSchema(schemaId),
      this.schemaRepository.getVersions(schemaId),
      this.schemaRepository.getQuestions(schemaId),
      this.schemaRepository.getColumns(schemaId),
    ]);
    return { schema, versions, questions, columns };
  }
}
