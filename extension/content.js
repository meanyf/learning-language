const wordSegmenter = new Intl.Segmenter(undefined, { granularity: "word" });
let savePopup;

document.addEventListener("click", (event) => {
  if (!event.isTrusted || (savePopup && event.target === savePopup)) {
    return;
  }

  savePopup?.remove();
  savePopup = undefined;

  const { clientX, clientY } = event;
  const caret = document.caretPositionFromPoint(clientX, clientY);
  if (caret?.offsetNode.nodeType !== Node.TEXT_NODE) {
    return;
  }

  const { offsetNode: textNode, offset } = caret;
  const segments = wordSegmenter.segment(textNode.data);
  const range = document.createRange();

  // The caret can land just after the last letter when you click its right half.
  for (const index of [offset, offset - 1]) {
    const word = segments.containing(index);
    if (!word?.isWordLike) {
      continue;
    }

    range.setStart(textNode, word.index);
    range.setEnd(textNode, word.index + word.segment.length);
    const clickedWord = Array.from(range.getClientRects()).some((rect) =>
      clientX >= rect.left && clientX < rect.right &&
      clientY >= rect.top && clientY < rect.bottom
    );

    if (clickedWord) {
      console.log("[Word Click]", word.segment);
      const sourceLanguage = textNode.parentElement?.closest("[lang]")
        ?.getAttribute("lang")?.trim() || "und";
      showSavePopup(word.segment, sourceLanguage, clientX, clientY);
      return;
    }
  }
}, { capture: true });

function showSavePopup(word, sourceLanguage, x, y) {
  const popup = document.createElement("div");
  popup.style.cssText = "all: initial; position: fixed; z-index: 2147483647;";
  const shadow = popup.attachShadow({ mode: "closed" });

  const style = document.createElement("style");
  style.textContent = `
    button {
      min-width: 154px;
      padding: 8px 12px;
      border: 0;
      border-radius: 6px;
      background: #1d4ed8;
      color: #fff;
      font: 600 14px/1.4 system-ui, sans-serif;
      cursor: pointer;
    }
    button:disabled { background: #374151; cursor: default; }
  `;

  const button = document.createElement("button");
  button.type = "button";
  button.textContent = "Сохранить";
  button.addEventListener("click", async (event) => {
    if (!event.isTrusted || button.disabled) {
      return;
    }

    button.disabled = true;
    button.textContent = "Сохраняем…";

    try {
      const result = await chrome.runtime.sendMessage({ type: "save-word", word, sourceLanguage });
      if (!result?.ok) {
        throw new Error("Word save request failed");
      }
      button.textContent = "Сохранено";
    } catch {
      button.textContent = "Ошибка. Повторить";
      button.disabled = false;
    }
  });

  shadow.append(style, button);
  document.documentElement.append(popup);
  const { width, height } = popup.getBoundingClientRect();
  popup.style.left = `${Math.max(4, Math.min(x + 8, innerWidth - width - 4))}px`;
  const popupY = y + 8 + height <= innerHeight ? y + 8 : y - height - 8;
  popup.style.top = `${Math.max(4, popupY)}px`;
  savePopup = popup;
}
