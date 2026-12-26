import { useClipboard } from "./useClipboard";

describe("useClipboard", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    Reflect.deleteProperty(document, "execCommand");
  });

  const stubClipboard = (writeText: () => Promise<void>) => {
    const execCommand = vi.fn(() => true);
    vi.stubGlobal("isSecureContext", true);
    vi.stubGlobal("navigator", { clipboard: { writeText } });
    Object.defineProperty(document, "execCommand", { value: execCommand, configurable: true });
    return execCommand;
  };

  it("falls back to execCommand when the Clipboard API rejects", async () => {
    const execCommand = stubClipboard(() => Promise.reject(new Error("NotAllowedError")));

    useClipboard().copy("text");

    await vi.waitFor(() => expect(execCommand).toHaveBeenCalledWith("copy"));
  });

  it("does not use execCommand when the Clipboard API succeeds", async () => {
    const execCommand = stubClipboard(() => Promise.resolve());

    useClipboard().copy("text");
    await Promise.resolve();

    expect(execCommand).not.toHaveBeenCalled();
  });
});
