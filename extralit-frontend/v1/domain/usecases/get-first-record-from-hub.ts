import type { DatasetCreation } from "../entities/hub/DatasetCreation";
import type { HubRepository } from "~/v1/infrastructure/repositories";

export class GetFirstRecordFromHub {
  constructor(private readonly hubRepository: HubRepository) {}

  execute(dataset: DatasetCreation) {
    return this.hubRepository.getFirstRecord(dataset);
  }
}
