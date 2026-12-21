import type { IDatasetRepository, JobId } from "../services/IDatasetRepository";
import type { DatasetCreation } from "../entities/hub/DatasetCreation";

export class UpdateDatasetUseCase {
  constructor(private readonly datasetRepository: IDatasetRepository) {}

  async execute(dataset: DatasetCreation, targetDatasetId: string): Promise<JobId> {
    return await this.datasetRepository.importDataset(targetDatasetId, dataset);
  }
}
