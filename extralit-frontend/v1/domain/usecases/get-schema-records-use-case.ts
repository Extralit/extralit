import type { RecordsPage } from "../entities/schema/RecordsPage";
import type { SchemaRecordRepository } from "~/v1/infrastructure/repositories/SchemaRecordRepository";
import type { GetRecordsOptions } from "~/v1/infrastructure/repositories/SchemaRecordRepository";

export class GetSchemaRecordsUseCase {
  constructor(private readonly recordRepository: SchemaRecordRepository) {}

  execute(schemaId: string, options: GetRecordsOptions = {}): Promise<RecordsPage> {
    return this.recordRepository.getRecords(schemaId, options);
  }
}
