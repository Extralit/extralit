import { ApiError } from "~/v1/domain/entities/error";
import type { AxiosInstance } from "axios";
import type { BackendMetadataMetric } from "../types";
import { mediumCache } from "./AxiosCache";

const RECORD_API_ERRORS = {
  ERROR_FETCHING_METADATA_METRIC: "ERROR_FETCHING_METADATA_METRIC",
};

export class MetadataMetricsRepository {
  constructor(private readonly axios: AxiosInstance) {}

  async getMetric(metadataId: string): Promise<BackendMetadataMetric> {
    try {
      const { data } = await this.axios.get<BackendMetadataMetric>(
        `/v1/metadata-properties/${metadataId}/metrics`,
        mediumCache()
      );

      return {
        id: metadataId,
        ...data,
      };
    } catch (error) {
      throw new ApiError(RECORD_API_ERRORS.ERROR_FETCHING_METADATA_METRIC, { cause: error });
    }
  }
}
