import type { Dataset } from "../entities/dataset/Dataset";
import type { DatasetExportSettings } from "../entities/dataset/DatasetExport";
import type { Progress } from "../entities/dataset/Progress";
import type { DatasetCreation } from "../entities/hub/DatasetCreation";

export type DatasetId = string;
export type JobId = string;

export interface IDatasetRepository {
  create(dataset: DatasetCreation): Promise<DatasetId>;
  publish(datasetId: string): Promise<boolean>;
  importDataset(datasetId: DatasetId, creation: DatasetCreation): Promise<JobId>;
  export(dataset: Dataset, exportSettings: DatasetExportSettings): Promise<JobId>;
  getById(id: string): Promise<Dataset>;
  getAll(): Promise<Array<Dataset>>;
  delete(datasetId: string);
  update(dataset: Partial<Dataset>): Promise<{ when: string }>;
  getProgress(datasetId: string): Promise<Progress>;
}
