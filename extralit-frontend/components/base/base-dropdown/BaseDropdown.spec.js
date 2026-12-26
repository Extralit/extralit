import { shallowMount } from "@vue/test-utils";
import BaseDropdown from "./BaseDropdown";

let wrapper = null;
const options = {
  props: {
    visible: false,
  },
};
beforeEach(() => {
  wrapper = shallowMount(BaseDropdown, options);
});

afterEach(() => {
  wrapper.unmount();
});

describe("BaseDropdownComponent", () => {
  it("render the component", () => {
    expect(wrapper.findComponent(BaseDropdown).exists()).toBe(true);
  });
  it("expect to show dropdown on click dropdown header", async () => {
    await testIfVisibleOnClickOnDropdown(true);
  });
  it("expect to close dropdown on click dropdown header", async () => {
    await wrapper.setProps({ visible: true });
    await testIfVisibleOnClickOnDropdown(false);
  });
});

const testIfVisibleOnClickOnDropdown = async (value) => {
  const dropdownHeader = wrapper.find(".dropdown__header");
  await dropdownHeader.trigger("click");
  expect(wrapper.emitted().visibility[0]).toEqual([value]);
};
