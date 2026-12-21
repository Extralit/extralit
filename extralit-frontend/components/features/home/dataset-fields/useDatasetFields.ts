import { ref, onMounted } from "vue";
import { useResolve } from "ts-injecty";
import type { Dataset } from "~/v1/domain/entities/dataset/Dataset";
import type { Field } from "~/v1/domain/entities/field/Field";
import { GetDatasetFieldsGroupedUseCase } from "~/v1/domain/usecases/get-dataset-fields-grouped-use-case";

export const useDatasetFields = ({ dataset }: { dataset: Dataset }) => {
  const getFieldsUseCase = useResolve(GetDatasetFieldsGroupedUseCase);
  const fields = ref<Array<Field>>([]);
  const isFieldsLoading = ref(false);

  onMounted(async () => {
    try {
      isFieldsLoading.value = true;

      fields.value = await getFieldsUseCase.execute(dataset.id);
    } catch {
      /* best-effort: leave fields empty if loading fails */
    } finally {
      isFieldsLoading.value = false;
    }
  });

  return {
    fields,
    isFieldsLoading,
  };
};
