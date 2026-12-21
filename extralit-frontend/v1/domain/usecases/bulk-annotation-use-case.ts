import type { IEventDispatcher } from "@codescouts/events";
import type { Record } from "../entities/record/Record";
import { RecordResponseUpdatedEvent } from "../events/RecordResponseUpdatedEvent";
import type { RecordCriteria } from "../entities/record/RecordCriteria";
import type { RecordStatus } from "../entities/record/RecordAnswer";
import type { GetRecordsByCriteriaUseCase } from "./get-records-by-criteria-use-case";
import type { LoadRecordsToAnnotateUseCase } from "./load-records-to-annotate-use-case";
import type { RecordRepository } from "~/v1/infrastructure/repositories";

export type AvailableStatus = Exclude<RecordStatus, "pending" | "valid">;

type Progress = (value: number) => void;

const RECORDS_TO_AFFECT = 1000;
const CHUNK_SIZE = 10;

export class BulkAnnotationUseCase {
  constructor(
    private readonly getRecords: GetRecordsByCriteriaUseCase,
    private readonly loadRecords: LoadRecordsToAnnotateUseCase,
    private readonly recordRepository: RecordRepository,
    private readonly eventDispatcher: IEventDispatcher
  ) {}

  async execute(
    status: AvailableStatus,
    criteria: RecordCriteria,
    recordReference: Record,
    selectedRecords: Array<Record>,
    affectAllRecords = false,
    progress: Progress = () => {
      /* no-op: progress reporting is optional */
    }
  ) {
    const records = [...selectedRecords];

    if (affectAllRecords) {
      const newCriteria = criteria.clone();
      newCriteria.page.goToFirst(RECORDS_TO_AFFECT);

      const allRecords = await this.getRecords.execute(newCriteria);

      records.push(...allRecords.records);
    }

    const allSuccessful = await this.save(status, recordReference, records, progress);

    if (affectAllRecords) {
      await this.loadRecords.load(criteria);
    }

    this.eventDispatcher.dispatch(new RecordResponseUpdatedEvent(recordReference));

    return allSuccessful;
  }

  private async save(
    status: AvailableStatus,
    recordReference: Record,
    selectedRecords: Array<Record>,
    progress: Progress = () => {
      /* no-op: progress reporting is optional */
    }
  ) {
    const results: Array<boolean> = [];

    const chunkOfRecords = this.chunk(selectedRecords, CHUNK_SIZE);

    for (const records of chunkOfRecords) {
      records.forEach((r) => r.answerWith(recordReference));

      const responses = await this.recordRepository.annotateBulkRecords(records, status);

      responses
        .filter((r) => r.success)
        .forEach(({ recordId, response }) => {
          const record = records.find((r) => r.id === recordId);

          record.submit(response);
        });

      const allSuccessful = responses.every((r) => r.success);

      progress(this.calculateProgress(results, selectedRecords));

      results.push(allSuccessful);
    }

    return results.every((r) => r);
  }

  private chunk<T>(array: Array<T>, size: number) {
    const chunks: Array<Array<T>> = [];

    for (let i = 0; i < array.length; i += size) {
      const chunk = array.slice(i, i + size);

      chunks.push(chunk);
    }

    return chunks;
  }

  private calculateProgress(results: Array<boolean>, records: Array<Record>): number {
    const value = (results.length * CHUNK_SIZE) / records.length;

    return Math.trunc(value * 100);
  }
}
