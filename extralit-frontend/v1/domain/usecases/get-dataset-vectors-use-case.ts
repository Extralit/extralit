import type { DatasetVector } from "../entities/vector/DatasetVector";
import type { VectorRepository } from "@/v1/infrastructure/repositories/VectorRepository";

export class GetDatasetVectorsUseCase {
  constructor(private readonly vectorRepository: VectorRepository) {}

  execute(datasetId: string): Promise<Array<DatasetVector>> {
    return this.vectorRepository.getVectors(datasetId);
  }
}
