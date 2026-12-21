import { DatasetCreationBuilder } from "../entities/hub/DatasetCreationBuilder";
import type { HubRepository } from "~/v1/infrastructure/repositories/HubRepository";

export class GetHfDatasetCreationUseCase {
  constructor(private readonly hubRepository: HubRepository) {}

  async execute(repoId: string) {
    const datasetInfo = await this.hubRepository.getDatasetCreation(repoId);

    const datasetCreation = new DatasetCreationBuilder(repoId, datasetInfo);

    return datasetCreation.build();
  }
}
