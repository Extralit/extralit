export const useClipboard = () => {
  const unsecuredCopy = (text) => {
    const textArea = document.createElement("textarea");
    textArea.value = text;
    document.body.append(textArea);
    textArea.focus();
    textArea.select();
    try {
      document.execCommand("copy");
    } catch (error) {
      // eslint-disable-next-line no-console
      console.error("Unable to copy to clipboard", error);
    }

    document.body.removeChild(textArea);
  };

  const copy = function (text) {
    if (window.isSecureContext && navigator.clipboard) {
      navigator.clipboard.writeText(text).catch(() => unsecuredCopy(text));
    } else {
      unsecuredCopy(text);
    }
  };

  return { copy };
};
