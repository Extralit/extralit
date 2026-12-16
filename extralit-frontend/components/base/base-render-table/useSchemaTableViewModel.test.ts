import { useSchemaTableViewModel } from "./useSchemaTableViewModel";
import { TableData } from "~/v1/domain/entities/table/TableData";
import { DataFrameSchema } from "~/v1/domain/entities/table/Schema";
import { type ValidationSchema } from "~/v1/domain/entities/table/Validation";

const getSchema = vi.hoisted(() => ({ fetch: vi.fn() }));

vi.mock("ts-injecty", () => ({ useResolve: vi.fn(() => getSchema) }));
vi.mock("@/v1/infrastructure/storage/DatasetStorage", () => ({
  useDataset: vi.fn(() => ({ state: { workspaceName: "workspace" } })),
}));

describe("useSchemaTableViewModel", () => {
  const validation: ValidationSchema = { name: "given", columns: {}, index: [] };
  const viewModel = (fetchSchema: boolean) => {
    const tableJSON = new TableData([], new DataFrameSchema([{ name: "col1", type: "string" }], [], null, "papers"));
    tableJSON.validation = validation;
    return useSchemaTableViewModel({ tableJSON, editable: false, hasValidValues: false, questions: [], fetchSchema });
  };

  beforeEach(() => getSchema.fetch.mockReset().mockResolvedValue([{ name: "fetched" }, null]));

  it("fetches the validation named by the schema", async () => {
    const { fetchValidation, validation: fetched } = viewModel(true);

    await fetchValidation();

    expect(getSchema.fetch).toHaveBeenCalledWith("workspace", "papers");
    expect(fetched.value).toEqual({ name: "fetched" });
  });

  it("uses the table's own validation when it opts out of fetching", async () => {
    const { fetchValidation, validation: given } = viewModel(false);

    await fetchValidation();

    expect(getSchema.fetch).not.toHaveBeenCalled();
    expect(given.value).toBe(validation);
  });
});
