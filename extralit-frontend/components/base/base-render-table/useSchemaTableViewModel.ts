import { isEqual } from "lodash";
import { computed, ref } from "vue";
import type { Ref } from "vue";
import { useResolve } from "ts-injecty";

import type { Question } from "@/v1/domain/entities/question/Question";
import { GetExtractionSchemaUseCase } from "@/v1/domain/usecases/get-extraction-schema-use-case";
import type { TableData } from "@/v1/domain/entities/table/TableData";
import type { ValidationSchema } from "@/v1/domain/entities/table/Validation";
import { DataFrameSchema } from "@/v1/domain/entities/table/Schema";

import { useDataset } from "@/v1/infrastructure/storage/DatasetStorage";
import { waitForAsyncValue } from "~/v1/infrastructure/services/useWait";

export interface SchemaTableViewModel {
  tableJSON: Ref<TableData>;
  validation: Readonly<Ref<ValidationSchema | null>>;
  indexColumns: Ref<Array<string>>;
  refColumns: Ref<Array<string>>;
  groupbyColumns: Ref<Array<string> | null>;
}

export const useSchemaTableViewModel = (props: {
  tableJSON: TableData;
  editable: boolean;
  hasValidValues: boolean;
  questions: Array<Question>;
  fetchSchema: boolean;
}) => {
  const getSchema = useResolve(GetExtractionSchemaUseCase);
  const { state: dataset } = useDataset();

  const fetchedValidation = ref<ValidationSchema | null>(null);
  // A table that does not fetch its schema validates against the one it was given
  const validation = computed(() =>
    props.fetchSchema ? fetchedValidation.value : (props.tableJSON?.validation ?? null)
  );
  const indexColumns = ref(props.tableJSON?.schema?.primaryKey || []);
  const refColumns = ref(
    props.tableJSON?.schema?.fields
      .map((field) => field.name)
      .filter(
        (name) =>
          typeof name === "string" &&
          (name.endsWith("_ref") ||
            (name.endsWith("_ID") &&
              !name.toLowerCase().startsWith(props.tableJSON?.schema?.schemaName?.toLowerCase())))
      ) || []
  );
  const groupbyColumns = ref(refColumns.value || null);

  const fetchValidation = async () => {
    if (!props.fetchSchema) {
      return;
    }
    var schemaName: string = props.tableJSON?.schema?.schemaName || props.tableJSON?.validation?.name;
    if (!schemaName) {
      return;
    }
    await waitForAsyncValue(() => dataset.workspaceName);

    const [schema, fileMetadata] = await getSchema.fetch(dataset.workspaceName, schemaName);

    // const schemaMetadataUpdate = {
    //   ...props.tableJSON.schema,
    //   ...fileMetadata
    // };
    const schemaMetadataUpdate = new DataFrameSchema(
      props.tableJSON?.schema?.fields || [],
      props.tableJSON?.schema?.primaryKey || [],
      fileMetadata,
      schemaName
    );

    if (!isEqual(props.tableJSON?.schema, schemaMetadataUpdate)) {
      props.tableJSON.schema = schemaMetadataUpdate;
    }
    fetchedValidation.value = schema;
  };

  return {
    validation,
    indexColumns,
    refColumns,
    groupbyColumns,
    fetchValidation,
  };
};
