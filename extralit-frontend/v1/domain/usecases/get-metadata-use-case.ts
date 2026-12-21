import { Metadata } from "../entities/metadata/Metadata";
import type { MetadataRepository } from "~/v1/infrastructure/repositories/MetadataRepository";

export class GetMetadataUseCase {
  constructor(private readonly metadataRepository: MetadataRepository) {}

  async execute(datasetId: string): Promise<Array<Metadata>> {
    const filters = await this.metadataRepository.getMetadataFilters(datasetId);

    const datasetsMetadata = filters.map((metadata) => {
      return new Metadata(
        metadata.id,
        metadata.name,
        metadata.title,
        metadata.settings,
        metadata.visible_for_annotators,
        metadata.dataset_id
      );
    });

    return datasetsMetadata;
  }
}
