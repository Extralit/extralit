import { ref, onMounted } from "vue";
import { useResolve } from "ts-injecty";
import type { Dataset } from "~/v1/domain/entities/dataset/Dataset";
import type { Question } from "~/v1/domain/entities/question/Question";
import { GetDatasetQuestionsGroupedUseCase } from "~/v1/domain/usecases/get-dataset-questions-grouped-use-case";

export const useDatasetQuestions = ({ dataset }: { dataset: Dataset }) => {
  const getQuestionsUseCase = useResolve(GetDatasetQuestionsGroupedUseCase);
  const questions = ref<Array<Question>>([]);
  const isQuestionsLoading = ref(false);

  onMounted(async () => {
    try {
      isQuestionsLoading.value = true;

      questions.value = await getQuestionsUseCase.execute(dataset.id);
    } catch {
      /* best-effort: leave questions empty if loading fails */
    } finally {
      isQuestionsLoading.value = false;
    }
  });

  return {
    questions,
    isQuestionsLoading,
  };
};
