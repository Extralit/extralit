import { ApiError } from "~/v1/domain/entities/error";
import type { AxiosInstance } from "axios";
import type { BackendField, Response } from "../types/";
import { mediumCache, revalidateCache } from "./AxiosCache";
import type { Field } from "~/v1/domain/entities/field/Field";
import type { FieldCreation } from "~/v1/domain/entities/hub/FieldCreation";

export const enum FIELD_API_ERRORS {
  GET_QUESTIONS = "ERROR_FETCHING_FIELDS",
  UPDATE = "ERROR_PATCHING_FIELDS",
}

export class FieldRepository {
  constructor(private readonly axios: AxiosInstance) {}

  async create(datasetId: string, field: FieldCreation): Promise<BackendField> {
    try {
      const { data } = await this.axios.post<BackendField>(`/v1/datasets/${datasetId}/fields`, {
        name: field.name,
        title: field.title,
        required: field.required,
        settings: {
          ...field.settings,
          type: field.settings.type.value, // Extract the string value from FieldType
        },
      });

      return data;
    } catch (error) {
      throw new ApiError(FIELD_API_ERRORS.UPDATE, { cause: error });
    }
  }

  async getFields(datasetId: string): Promise<Array<BackendField>> {
    try {
      const { data } = await this.axios.get<Response<Array<BackendField>>>(
        `/v1/datasets/${datasetId}/fields`,
        mediumCache()
      );

      return data.items;
    } catch (error) {
      throw new ApiError(FIELD_API_ERRORS.GET_QUESTIONS, { cause: error });
    }
  }

  async update(field: Field): Promise<BackendField> {
    try {
      const { data } = await this.axios.patch<BackendField>(`/v1/fields/${field.id}`, this.createRequest(field));

      revalidateCache(`/v1/datasets/${field.datasetId}/fields`);

      return data;
    } catch (error) {
      throw new ApiError(FIELD_API_ERRORS.UPDATE, { cause: error });
    }
  }

  private createRequest({ name, title, settings }: Field): Partial<BackendField> {
    return {
      title: !title || title === "" ? name : title,
      settings: {
        ...settings,
        // Ensure type is serialized as string value if it's a FieldType object
        type: typeof settings.type === "object" && settings.type?.value ? settings.type.value : settings.type,
      },
    };
  }
}
