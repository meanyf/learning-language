const wordSegmenter = new Intl.Segmenter(undefined, { granularity: "word" });
let savePopup;

document.addEventListener("click", (event) => {
  if (!event.isTrusted || event.target === savePopup?.element) {
    return;
  }

  hideSavePopup();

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
    const rectIndex = Array.from(range.getClientRects()).findIndex((rect) =>
      clientX >= rect.left && clientX < rect.right &&
      clientY >= rect.top && clientY < rect.bottom
    );

    if (rectIndex !== -1) {
      console.log("[Word Click]", word.segment);
      const sourceLanguage = textNode.parentElement?.closest("[lang]")
        ?.getAttribute("lang")?.trim() || "und";
      showSavePopup(word.segment, sourceLanguage, range, rectIndex);
      return;
    }
  }
}, { capture: true });

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") {
    hideSavePopup();
  }
}, { capture: true });

document.addEventListener("scroll", positionSavePopup, { capture: true, passive: true });
window.addEventListener("resize", positionSavePopup);

function showSavePopup(word, sourceLanguage, range, rectIndex) {
  const popup = document.createElement("div");
  popup.style.cssText = "all: initial; position: fixed; z-index: 2147483647;";
  const shadow = popup.attachShadow({ mode: "closed" });

  const style = document.createElement("style");
  style.textContent = `
    button, .translation {
      padding: 5px 9px;
      border: 0;
      border-radius: 6px;
      background: #1d4ed8;
      color: #fff;
      font: 600 12px/1.4 system-ui, sans-serif;
    }
    button { white-space: nowrap; cursor: pointer; }
    button:disabled { background: #374151; cursor: default; }
    .translation {
      display: block;
      max-width: min(320px, calc(100vw - 26px));
      overflow-wrap: anywhere;
    }
  `;

  const button = document.createElement("button");
  button.type = "button";
  button.textContent = "Сохранить";
  let wordId;
  button.addEventListener("click", async (event) => {
    if (!event.isTrusted || button.disabled) {
      return;
    }

    button.disabled = true;
    button.textContent = wordId ? "Переводим…" : "Сохраняем…";
    positionSavePopup();

    try {
      if (!wordId) {
        const result = await chrome.runtime.sendMessage({ type: "save-word", word, sourceLanguage });
        if (!result?.ok) {
          throw new Error("Word save request failed");
        }
        wordId = result.wordId;
      }
      if (savePopup?.element !== popup) {
        return;
      }
      button.textContent = "Переводим…";
      positionSavePopup();

      const translation = await waitForTranslation(wordId, popup);
      if (savePopup?.element !== popup) {
        return;
      }
      const label = document.createElement("span");
      label.className = "translation";
      label.setAttribute("role", "status");
      label.textContent = translation;
      button.replaceWith(label);
    } catch {
      if (savePopup?.element !== popup) {
        return;
      }
      button.textContent = wordId ? "Проверить перевод" : "Ошибка. Повторить";
      button.disabled = false;
    }
    positionSavePopup();
  });

  shadow.append(style, button);
  document.documentElement.append(popup);
  savePopup = { element: popup, range, rectIndex };
  positionSavePopup();
}

async function waitForTranslation(wordId, popup) {
  const deadline = Date.now() + 60000;
  while (savePopup?.element === popup && Date.now() < deadline) {
    const result = await chrome.runtime.sendMessage({ type: "get-translation", wordId });
    if (!result?.ok) {
      throw new Error("Translation request failed");
    }
    if (result.translation !== null) {
      return result.translation;
    }
    await new Promise((resolve) => setTimeout(resolve, 1000));
  }
  if (savePopup?.element === popup) {
    throw new Error("Translation is still pending");
  }
}

function hideSavePopup() {
  savePopup?.element.remove();
  savePopup = undefined;
}

function positionSavePopup() {
  if (!savePopup) {
    return;
  }

  const { element, range, rectIndex } = savePopup;
  const rects = range.getClientRects();
  const word = rects[rectIndex] ?? rects[0];
  if (range.collapsed || !word) {
    hideSavePopup();
    return;
  }

  const { clientWidth, clientHeight } = document.documentElement;
  const wordInView = word.bottom > 0 && word.top < clientHeight &&
    word.right > 0 && word.left < clientWidth;
  element.style.visibility = wordInView ? "visible" : "hidden";
  if (!wordInView) {
    return;
  }

  const gap = 4;
  const { width, height } = element.getBoundingClientRect();
  const belowWord = word.bottom + gap;
  const top = belowWord + height <= clientHeight - gap
    ? belowWord
    : word.top - height - gap;
  element.style.left = `${Math.max(gap, Math.min(word.left, clientWidth - width - gap))}px`;
  element.style.top = `${Math.max(gap, top)}px`;
}
