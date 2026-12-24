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
      const sentenceSelection = getSentenceSelection(textNode, index);
      const selectedWord = sentenceSelection
        ? sentenceSelection.contextWords[sentenceSelection.wordPosition - 1]
        : word.segment;
      console.log("[Word Click]", selectedWord);
      const sourceLanguage = textNode.parentElement?.closest("[lang]")
        ?.getAttribute("lang")?.trim() || "und";
      showSavePopup(selectedWord, sourceLanguage, sentenceSelection, range, rectIndex);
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

function showSavePopup(word, sourceLanguage, sentenceSelection, range, rectIndex) {
  const popup = document.createElement("div");
  popup.style.cssText = "all: initial; position: fixed; z-index: 2147483647;";
  const shadow = popup.attachShadow({ mode: "closed" });

  const style = document.createElement("style");
  style.textContent = `
    button {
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
      box-sizing: border-box;
      width: max-content;
      max-width: min(320px, calc(100vw - 8px));
      max-height: var(--popup-max-height, calc(100vh - 8px));
      overflow: auto;
      overscroll-behavior: contain;
      overflow-wrap: anywhere;
      padding: 10px 12px;
      border: 1px solid #dbe3ef;
      border-radius: 8px;
      background: #fff;
      color: #172033;
      box-shadow: 0 4px 16px #17203326;
      font: 400 14px/1.45 system-ui, sans-serif;
    }
    .translation p { margin: 0; }
    .translation .context {
      margin-top: 8px;
      padding-top: 8px;
      border-top: 1px solid #e5eaf2;
    }
    .translation .context-translation { margin-top: 3px; color: #475569; }
    .word-set-picker {
      display: grid;
      gap: 6px;
      margin-top: 8px;
      padding-top: 8px;
      border-top: 1px solid #e5eaf2;
    }
    .word-set-picker > [hidden] { display: none; }
    .word-set-picker select {
      min-width: 0;
      width: 100%;
      padding: 5px;
      color: #172033;
      background: #fff;
      border: 1px solid #aeb9ca;
      border-radius: 6px;
      font: inherit;
    }
    .word-set-picker button { white-space: normal; }
    .word-set-picker p { font-size: 12px; color: #475569; }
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
        const result = await chrome.runtime.sendMessage({
          type: "save-word", word, sourceLanguage, ...sentenceSelection,
        });
        if (!result?.ok) {
          throw new Error("Word save request failed");
        }
        wordId = result.wordId;
      }
      if (savePopup?.element !== popup) {
        return;
      }
      if (button.parentNode === shadow) {
        const card = document.createElement("div");
        card.className = "translation";
        button.replaceWith(card);
        card.append(button, createWordSetPicker(wordId, positionSavePopup));
      }
      button.textContent = "Переводим…";
      positionSavePopup();

      const result = await waitForTranslation(wordId, popup);
      if (savePopup?.element !== popup) {
        return;
      }
      button.replaceWith(createTranslationDetails(word, result));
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

function createTranslationDetails(word, { lemma, translation, context, contextTranslation }) {
  const card = document.createElement("div");
  card.setAttribute("role", "status");

  const heading = document.createElement("p");
  const dictionaryWord = document.createElement("strong");
  dictionaryWord.textContent = lemma || word;
  heading.append(dictionaryWord, ` — ${translation}`);
  card.append(heading);

  if (context) {
    const example = document.createElement("p");
    example.className = "context";
    example.textContent = context;
    card.append(example);
  }
  if (contextTranslation) {
    const exampleTranslation = document.createElement("p");
    exampleTranslation.className = "context-translation";
    exampleTranslation.textContent = contextTranslation;
    card.append(exampleTranslation);
  }
  return card;
}

async function waitForTranslation(wordId, popup) {
  const deadline = Date.now() + 60000;
  while (savePopup?.element === popup && Date.now() < deadline) {
    const result = await chrome.runtime.sendMessage({ type: "get-translation", wordId });
    if (!result?.ok) {
      throw new Error("Translation request failed");
    }
    if (result.translation !== null) {
      return result;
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
  const spaceBelow = clientHeight - Math.max(0, word.bottom) - 2 * gap;
  const spaceAbove = Math.min(clientHeight, word.top) - 2 * gap;
  element.style.setProperty("--popup-max-height", `${Math.max(0, spaceAbove, spaceBelow)}px`);
  const { width, height } = element.getBoundingClientRect();
  const belowWord = word.bottom + gap;
  const top = height <= spaceBelow || spaceBelow >= spaceAbove
    ? belowWord
    : word.top - height - gap;
  element.style.left = `${Math.max(gap, Math.min(word.left, clientWidth - width - gap))}px`;
  element.style.top = `${Math.max(gap, top)}px`;
}
