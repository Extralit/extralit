import { shallowMount } from "@vue/test-utils";
import ChatField from "./chat-field/ChatField.vue";
import TextField from "./text-field/TextField.vue";

vi.mock("./text-field/useTextFieldViewModel", () => ({ useTextFieldViewModel: () => ({}) }));
vi.mock("./chat-field/useChatFieldViewModel", () => ({ useChatFieldViewModel: () => ({}) }));

const TEXT = "p <LOD & a &amp; b<br />end";

it("shows plain text and chat values as they were written", () => {
  const text = shallowMount(TextField, { props: { id: "f", title: "t", fieldText: TEXT } });
  const chat = shallowMount(ChatField, { props: { id: "f", title: "t", content: [{ role: "user", content: TEXT }] } });

  expect(text.find(".content-area > div").element.textContent).toBe(TEXT);
  expect(chat.find(".chat__bubble > span").element.textContent).toBe(TEXT);
});
