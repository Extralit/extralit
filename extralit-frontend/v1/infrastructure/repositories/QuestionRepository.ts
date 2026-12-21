import { ApiError } from "~/v1/domain/entities/error";
import type { AxiosInstance } from "axios";
import type { Response, BackendQuestion } from "../types";
import { mediumCache, revalidateCache } from "./AxiosCache";
import type { Question } from "~/v1/domain/entities/question/Question";
import type { IQuestionRepository } from "~/v1/domain/services/IQuestionRepository";
import type { QuestionCreation } from "~/v1/domain/entities/hub/QuestionCreation";
import type { DatasetId } from "~/v1/domain/services/IDatasetRepository";

export const enum QUESTION_API_ERRORS {
  GET_QUESTIONS = "ERROR_FETCHING_QUESTIONS",
  UPDATE = "ERROR_PATCHING_QUESTIONS",
}

export class QuestionRepository implements IQuestionRepository {
  constructor(private readonly axios: AxiosInstance) {}

  async create(datasetId: DatasetId, question: QuestionCreation): Promise<BackendQuestion> {
    try {
      const { data } = await this.axios.post<BackendQuestion>(`/v1/datasets/${datasetId}/questions`, {
        name: question.name,
        title: question.title,
        required: question.required,
        settings: question.settings,
      });

      return data;
    } catch (error) {
      throw new ApiError(QUESTION_API_ERRORS.UPDATE, { cause: error });
    }
  }

  async getQuestions(datasetId: string): Promise<Array<BackendQuestion>> {
    try {
      const { data } = await this.axios.get<Response<Array<BackendQuestion>>>(
        `/v1/datasets/${datasetId}/questions`,
        mediumCache()
      );

      return data.items;
    } catch (error) {
      throw new ApiError(QUESTION_API_ERRORS.GET_QUESTIONS, { cause: error });
    }
  }

  async update(question: Question): Promise<BackendQuestion> {
    try {
      const { data } = await this.axios.patch<BackendQuestion>(
        `/v1/questions/${question.id}`,
        this.createRequest(question)
      );

      revalidateCache(`/v1/datasets/${question.datasetId}/questions`);

      return data;
    } catch (error) {
      throw new ApiError(QUESTION_API_ERRORS.UPDATE, { cause: error });
    }
  }

  private createRequest({ description, title, settings }: Question): Partial<BackendQuestion> {
    const newDescription = description?.trim() !== "" ? description.trim() : null;

    return {
      title,
      description: newDescription,
      settings: {
        ...(settings as any),
        visible_options: settings.shouldShowVisibleOptions ? settings.visible_options : undefined,
        strict: settings.strict,
      },
    };
  }
}
