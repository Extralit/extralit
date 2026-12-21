import { ApiError } from "~/v1/domain/entities/error";
import type { AxiosInstance } from "axios";
import type { BackendVector } from "../types/vector";
import type { Response } from "../types";
import { mediumCache, revalidateCache } from "./AxiosCache";
import type { Vector } from "~/v1/domain/entities/vector/Vector";

const enum VECTOR_API_ERRORS {
  FETCHING = "ERROR_FETCHING_VECTORS",
  UPDATE = "ERROR_PATCHING_VECTORS",
}

export class VectorRepository {
  constructor(private readonly axios: AxiosInstance) {}

  async getVectors(datasetId: string): Promise<Array<BackendVector>> {
    try {
      const { data } = await this.axios.get<Response<Array<BackendVector>>>(
        `/v1/datasets/${datasetId}/vectors-settings`,
        mediumCache()
      );

      return data.items;
    } catch (error) {
      throw new ApiError(VECTOR_API_ERRORS.FETCHING, { cause: error });
    }
  }

  async update(vector: Vector): Promise<BackendVector> {
    try {
      const { data } = await this.axios.patch<BackendVector>(
        `/v1/vectors-settings/${vector.id}`,
        this.createRequest(vector)
      );

      revalidateCache(`/v1/datasets/${vector.datasetId}/vectors-settings`);

      return data;
    } catch (error) {
      throw new ApiError(VECTOR_API_ERRORS.UPDATE, { cause: error });
    }
  }

  private createRequest({ title }: Vector): Partial<BackendVector> {
    return {
      title,
    };
  }
}
