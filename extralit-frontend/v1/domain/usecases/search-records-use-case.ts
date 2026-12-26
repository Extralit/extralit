import type { RecordsPage } from "../entities/schema/RecordsPage";
import type { SearchCriteria } from "../entities/search/SearchCriteria";
import type { SchemaRecordRepository } from "~/v1/infrastructure/repositories/SchemaRecordRepository";

export class SearchRecordsUseCase {
  constructor(private readonly recordRepository: SchemaRecordRepository) {}

  execute(schemaId: string, criteria: SearchCriteria): Promise<RecordsPage> {
    return this.recordRepository.searchRecords(schemaId, criteria);
  }
}
