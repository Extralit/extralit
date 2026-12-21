import type { AxiosInstance } from "axios";
import type { Response } from "../types";
import type { components } from "~/types/generated/api";
import { mediumCache, revalidateCache } from "./AxiosCache";

// Sourced from openapi/v1.json; regenerate with `npm run api:types`.
type BackendWorkspace = components["schemas"]["Workspace"];

const enum WORKSPACES_API_ERRORS {
  GET_WORKSPACES = "GET_WORKSPACES",
  CREATE_WORKSPACE = "CREATE_WORKSPACE",
  NETWORK_ERROR = "NETWORK_ERROR",
  UNAUTHORIZED = "UNAUTHORIZED",
  SERVER_ERROR = "SERVER_ERROR",
}

export class WorkspaceRepositoryError extends Error {
  constructor(
    public readonly type: WORKSPACES_API_ERRORS,
    public readonly originalError: any,
    message?: string
  ) {
    super(message || `Workspace API error: ${type}`);
    this.name = "WorkspaceRepositoryError";
  }
}

export class WorkspaceRepository {
  constructor(private readonly axios: AxiosInstance) {}

  async getWorkspaces(): Promise<Array<BackendWorkspace>> {
    try {
      const { data } = await this.axios.get<Response<Array<BackendWorkspace>>>("/v1/me/workspaces", mediumCache());

      return data.items;
    } catch (error: any) {
      const errorType = this.categorizeError(error);
      throw new WorkspaceRepositoryError(errorType, error, this.getErrorMessage(errorType, error));
    }
  }

  async getWorkspacesWithRetry(maxRetries = 3, retryDelay = 1000): Promise<Array<BackendWorkspace>> {
    let lastError: WorkspaceRepositoryError;

    for (let attempt = 1; attempt <= maxRetries; attempt++) {
      try {
        return await this.getWorkspaces();
      } catch (error) {
        lastError = error as WorkspaceRepositoryError;

        // Don't retry for certain error types
        if (lastError.type === WORKSPACES_API_ERRORS.UNAUTHORIZED) {
          throw lastError;
        }

        if (attempt < maxRetries) {
          console.warn(`Workspace API retry attempt ${attempt} failed:`, error);
          await new Promise((resolve) => setTimeout(resolve, retryDelay * attempt));
        }
      }
    }

    throw lastError!;
  }

  async create(name: string): Promise<BackendWorkspace> {
    try {
      const { data } = await this.axios.post<BackendWorkspace>("/v1/workspaces", {
        name,
      });

      revalidateCache("/v1/me/workspaces");

      return data;
    } catch (error: any) {
      const errorType = this.categorizeError(error);
      throw new WorkspaceRepositoryError(errorType, error, this.getErrorMessage(errorType, error));
    }
  }

  private categorizeError(error: any): WORKSPACES_API_ERRORS {
    if (!error.response) {
      return WORKSPACES_API_ERRORS.NETWORK_ERROR;
    }

    const status = error.response.status;

    if (status === 401 || status === 403) {
      return WORKSPACES_API_ERRORS.UNAUTHORIZED;
    }

    if (status >= 500) {
      return WORKSPACES_API_ERRORS.SERVER_ERROR;
    }

    // Default to GET_WORKSPACES for other errors
    return WORKSPACES_API_ERRORS.GET_WORKSPACES;
  }

  private getErrorMessage(errorType: WORKSPACES_API_ERRORS, _originalError: any): string {
    switch (errorType) {
      case WORKSPACES_API_ERRORS.NETWORK_ERROR:
        return "Network error occurred while fetching workspaces. Please check your connection.";
      case WORKSPACES_API_ERRORS.UNAUTHORIZED:
        return "You are not authorized to access workspaces. Please log in again.";
      case WORKSPACES_API_ERRORS.SERVER_ERROR:
        return "Server error occurred while fetching workspaces. Please try again later.";
      case WORKSPACES_API_ERRORS.GET_WORKSPACES:
        return "Failed to fetch workspaces. Please try again.";
      case WORKSPACES_API_ERRORS.CREATE_WORKSPACE:
        return "Failed to create workspace. Please try again.";
      default:
        return "An unexpected error occurred.";
    }
  }
}
