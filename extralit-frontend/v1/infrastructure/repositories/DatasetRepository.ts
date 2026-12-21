import { ApiError } from "~/v1/domain/entities/error";
import type { AxiosInstance } from "axios";
import type {
  BackendDataset,
  BackendDatasetFeedbackTaskResponse,
  BackendDatasetWithWorkspace,
  BackendJob,
  BackendProgress,
  BackendUpdateDataset,
} from "../types/dataset";
import type { Response } from "../types";
import { largeCache, revalidateCache } from "./AxiosCache";
import type { DatasetId, IDatasetRepository, JobId } from "@/v1/domain/services/IDatasetRepository";
import { Dataset } from "~/v1/domain/entities/dataset/Dataset";
import { Progress } from "~/v1/domain/entities/dataset/Progress";
import type { DatasetCreation } from "~/v1/domain/entities/hub/DatasetCreation";
import type { DatasetExportSettings } from "~/v1/domain/entities/dataset/DatasetExport";

export const DATASET_API_ERRORS = {
  ERROR_FETCHING_FEEDBACK_DATASETS: "ERROR_FETCHING_FEEDBACK_DATASETS",
  ERROR_FETCHING_WORKSPACES: "ERROR_FETCHING_WORKSPACES",
  ERROR_FETCHING_DATASET_INFO: "ERROR_FETCHING_DATASET_INFO",
  ERROR_CREATING_DATASET: "ERROR_CREATING_DATASET",
  ERROR_FETCHING_WORKSPACE_INFO: "ERROR_FETCHING_WORKSPACE_INFO",
  ERROR_PATCHING_DATASET_GUIDELINES: "ERROR_PATCHING_DATASET_GUIDELINES",
  ERROR_DELETING_DATASET: "ERROR_DELETING_DATASET",
  ERROR_FETCHING_DATASET_PROGRESS: "ERROR_FETCHING_DATASET_PROGRESS",
  ERROR_PUBLISHING_DATASET: "ERROR_PUBLISHING_DATASET",
  ERROR_IMPORTING_DATASET: "ERROR_IMPORTING_DATASET",
  ERROR_EXPORTING_DATASET: "ERROR_EXPORTING_DATASET",
};

export class DatasetRepository implements IDatasetRepository {
  constructor(private readonly axios: AxiosInstance) {}

  async create(dataset: DatasetCreation): Promise<DatasetId> {
    try {
      const { data } = await this.axios.post<BackendDataset>("/v1/datasets", {
        name: dataset.name,
        workspace_id: dataset.workspace.id,

        metadata: {
          repoId: dataset.repoId,
          subset: dataset.selectedSubset.name,
          split: dataset.selectedSubset.selectedSplit.name,
          mapping: dataset.mappings,
          imported: "UI",
        },
      });

      return data.id;
    } catch (error) {
      throw new ApiError(DATASET_API_ERRORS.ERROR_CREATING_DATASET, { cause: error });
    }
  }

  async publish(datasetId: string): Promise<boolean> {
    try {
      const { data } = await this.axios.put(`/v1/datasets/${datasetId}/publish`);

      revalidateCache(`/v1/datasets/${datasetId}`);

      return data.id === datasetId;
    } catch (error) {
      throw new ApiError(DATASET_API_ERRORS.ERROR_PUBLISHING_DATASET, { cause: error });
    }
  }

  async importDataset(datasetId: DatasetId, creation: DatasetCreation): Promise<JobId> {
    try {
      // Check if this is an ImportHistory-based dataset
      if (creation.importHistoryId) {
        const { data } = await this.axios.post<BackendJob>(`/v1/datasets/${datasetId}/import`, {
          history_id: creation.importHistoryId,
          mapping: creation.mappings,
        });

        return data.id;
      } else {
        // Original HuggingFace Hub import
        const { data } = await this.axios.post<BackendJob>(`/v1/datasets/${datasetId}/import-hub`, {
          name: creation.repoId,
          subset: creation.selectedSubset.name,
          split: creation.selectedSubset.selectedSplit.name,
          mapping: creation.mappings,
        });

        return data.id;
      }
    } catch (error) {
      throw new ApiError(DATASET_API_ERRORS.ERROR_IMPORTING_DATASET, { cause: error });
    }
  }

  async export(dataset: Dataset, exportSettings: DatasetExportSettings): Promise<JobId> {
    try {
      const { id } = dataset;
      const { name, subset, split, isPrivate, hfToken } = exportSettings;

      const { data } = await this.axios.post<BackendJob>(`/v1/datasets/${id}/export`, {
        name,
        subset,
        split,
        private: isPrivate,
        token: hfToken,
      });

      return data.id;
    } catch (error) {
      throw new ApiError(DATASET_API_ERRORS.ERROR_EXPORTING_DATASET, { cause: error });
    }
  }

  async getById(id: string): Promise<Dataset> {
    const dataset = await this.getDatasetById(id);
    const workspace = await this.getWorkspaceById(dataset.workspace_id);

    return new Dataset(
      dataset.id,
      dataset.name,
      dataset.guidelines,
      dataset.status,
      dataset.workspace_id,
      workspace,
      dataset.allow_extra_metadata,
      {
        strategy: dataset.distribution.strategy,
        minSubmitted: dataset.distribution.min_submitted,
      },
      dataset.metadata,
      dataset.inserted_at,
      dataset.updated_at,
      dataset.last_activity_at
    );
  }

  async getAll(): Promise<Array<Dataset>> {
    const response = await this.getDatasets();

    const feedbackDatasets = response.feedbackDatasetsWithWorkspaces.map((datasetFromBackend) => {
      return new Dataset(
        datasetFromBackend.id,
        datasetFromBackend.name,
        datasetFromBackend.guidelines,
        datasetFromBackend.status,
        datasetFromBackend.workspace_id,
        datasetFromBackend.workspace_name,
        datasetFromBackend.allow_extra_metadata,
        {
          strategy: datasetFromBackend.distribution.strategy,
          minSubmitted: datasetFromBackend.distribution.min_submitted,
        },
        datasetFromBackend.metadata,
        datasetFromBackend.inserted_at,
        datasetFromBackend.updated_at,
        datasetFromBackend.last_activity_at
      );
    });

    return [...feedbackDatasets];
  }

  async update({ id, ...dataset }: Partial<Dataset>) {
    const request: Partial<BackendUpdateDataset> = {};

    if ("allowExtraMetadata" in dataset) {
      request.allow_extra_metadata = dataset.allowExtraMetadata;
    }

    if ("guidelines" in dataset) {
      request.guidelines = dataset.guidelines?.trim() ?? null;
    }

    if ("distribution" in dataset) {
      request.distribution = {
        strategy: dataset.distribution.strategy,
        min_submitted: dataset.distribution.minSubmitted,
      };
    }

    try {
      const { data } = await this.axios.patch<BackendDatasetFeedbackTaskResponse>(`/v1/datasets/${id}`, request);

      revalidateCache(`/v1/datasets/${id}`);
      revalidateCache(`/v1/datasets/${id}/progress`);

      return {
        when: data.updated_at,
      };
    } catch (error) {
      throw new ApiError(DATASET_API_ERRORS.ERROR_PATCHING_DATASET_GUIDELINES, { cause: error });
    }
  }

  async delete(datasetId: string) {
    try {
      await this.axios.delete(`/v1/datasets/${datasetId}`, {
        validateStatus: (status) => status === 200,
      });
    } catch (error) {
      throw new ApiError(DATASET_API_ERRORS.ERROR_DELETING_DATASET, { cause: error });
    }
  }

  async getProgress(datasetId: string): Promise<Progress> {
    try {
      const { data } = await this.axios.get<BackendProgress>(`/v1/datasets/${datasetId}/progress`, largeCache());

      return new Progress(data.total, data.completed, data.pending, data.users);
    } catch (error) {
      throw new ApiError(DATASET_API_ERRORS.ERROR_DELETING_DATASET, { cause: error });
    }
  }

  private async getDatasetById(datasetId: string) {
    try {
      const { data } = await this.axios.get<BackendDataset>(`/v1/datasets/${datasetId}`, largeCache());

      return data;
    } catch (error) {
      throw new ApiError(DATASET_API_ERRORS.ERROR_FETCHING_DATASET_INFO, { cause: error });
    }
  }

  private async getWorkspaceById(workspaceId: string) {
    try {
      const { data: responseWorkspace } = await this.axios.get(`/v1/workspaces/${workspaceId}`, largeCache());

      const { name } = responseWorkspace || { name: null };

      return name;
    } catch (error) {
      throw new ApiError(DATASET_API_ERRORS.ERROR_FETCHING_WORKSPACE_INFO, { cause: error });
    }
  }

  private fetchFeedbackDatasets = async () => {
    try {
      const { data } = await this.axios.get<Response<Array<BackendDataset>>>("/v1/me/datasets");

      return data;
    } catch (error) {
      throw new ApiError(DATASET_API_ERRORS.ERROR_FETCHING_FEEDBACK_DATASETS, { cause: error });
    }
  };

  private fetchWorkspaces = async () => {
    try {
      const { data } = await this.axios.get("v1/me/workspaces");

      return data.items;
    } catch (error) {
      throw new ApiError(DATASET_API_ERRORS.ERROR_FETCHING_WORKSPACES, { cause: error });
    }
  };

  private factoryFeedbackDatasetsWithCorrespondingWorkspaceName = (
    feedbackDatasets,
    workspaces
  ): Array<BackendDatasetWithWorkspace> => {
    const newFeedbackDatasets = feedbackDatasets.map((feedbackDataset) => {
      return {
        ...feedbackDataset,
        workspace_name: workspaces.find((workspace) => workspace.id === feedbackDataset.workspace_id)?.name || "",
      };
    });
    return newFeedbackDatasets;
  };

  private getDatasets = async () => {
    const [newDatasets, workspaces] = await Promise.all([this.fetchFeedbackDatasets(), this.fetchWorkspaces()]);

    const { items: feedbackTaskDatasets } = newDatasets;

    const feedbackDatasetsWithWorkspaces = this.factoryFeedbackDatasetsWithCorrespondingWorkspaceName(
      feedbackTaskDatasets,
      workspaces
    );

    return { feedbackDatasetsWithWorkspaces };
  };
}
