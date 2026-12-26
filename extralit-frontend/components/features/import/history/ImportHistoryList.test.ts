import { flushPromises, shallowMount } from "@vue/test-utils";
import ImportHistoryList from "./ImportHistoryList.vue";

const execute = vi.hoisted(() => vi.fn());
vi.mock("ts-injecty", () => ({ useResolve: () => ({ execute }) }));

describe("ImportHistoryList", () => {
  const item = { id: "import-1", filename: "refs.bib", created_at: "2026-01-01T00:00:00Z", metadata: {} };

  it("opens an import from its row, with no second handler on the actions cell", async () => {
    execute.mockResolvedValue({ items: [item], total: 1, page: 1, pages: 1, size: 20 });
    const wrapper = shallowMount(ImportHistoryList, {
      props: { workspace: { id: "ws" } },
      global: {
        stubs: { BaseSimpleTable: { name: "BaseSimpleTable", props: ["columns", "data"], template: "<div />" } },
      },
    });
    await flushPromises();
    const table = wrapper.findComponent({ name: "BaseSimpleTable" });

    table.vm.$emit("row-click", new MouseEvent("click"), { getData: () => table.props("data")[0] });

    expect(wrapper.emitted("view-details")).toEqual([
      [expect.objectContaining({ importId: "import-1", filename: "refs.bib" })],
    ]);
    // Tabulator also fires rowClick for a click on a cell, so a cellClick would open it twice
    expect(table.props("columns").some((column) => column.cellClick)).toBe(false);

    const { formatter } = table.props("columns").find((column) => column.field === "filename");
    expect(formatter({ getValue: () => '"><img src=x onerror=alert(1)>' })).not.toContain("<img");
  });
});
