import { ApiError } from "~/v1/domain/entities/error";
import type { AxiosInstance } from "axios";
import type { Response } from "../types";
import { mediumCache } from "./AxiosCache";

interface BackendAgent {
  question: {
    id: string;
    name: string;
  };

  agents: Array<string>;
}

const enum AGENTS_API_ERRORS {
  GET_AGENTS = "GET_AGENTS",
}

export class AgentRepository {
  constructor(private readonly axios: AxiosInstance) {}
  async getAgents(datasetId: string): Promise<Array<BackendAgent>> {
    try {
      const { data } = await this.axios.get<Response<Array<BackendAgent>>>(
        `/v1/datasets/${datasetId}/records/search/suggestions/options`,
        mediumCache()
      );

      return data.items;
    } catch (error) {
      throw new ApiError(AGENTS_API_ERRORS.GET_AGENTS, { cause: error });
    }
  }
}
