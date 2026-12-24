const contextSentenceSegmenter = new Intl.Segmenter(undefined, { granularity: "sentence" });
const contextBoundary = "\u0000";

function getSentenceSelection(textNode, wordOffset) {
  let block = textNode.parentElement;
  while (block && isInlineContextElement(getComputedStyle(block).display)) {
    block = block.parentElement;
  }
  if (!block) {
    return undefined;
  }

  let text = "";
  let clickedIndex;

  // Собираем текст с вложенной разметкой и запоминаем позицию клика.
  function collectText(node, visibility) {
    if (node.nodeType === Node.TEXT_NODE) {
      if (visibility !== "visible") {
        text += " ";
        return;
      }
      if (node === textNode) {
        clickedIndex = text.length + wordOffset;
      }
      text += node.data.replaceAll(contextBoundary, " ").replace(/\s/gu, " ");
      return;
    }
    if (node.nodeType !== Node.ELEMENT_NODE) {
      return;
    }
    const style = getComputedStyle(node);
    const { display } = style;
    if (display === "none") {
      return;
    }
    if (node !== block && (node.tagName === "BR" || !isInlineContextElement(display))) {
      text += contextBoundary;
      return;
    }
    for (const child of node.childNodes) {
      collectText(child, style.visibility);
    }
  }

  collectText(block);
  if (clickedIndex === undefined) {
    return undefined;
  }

  const start = Math.max(
    text.lastIndexOf(contextBoundary, clickedIndex),
    text.lastIndexOf(";", clickedIndex)
  ) + 1;
  const nextBoundary = text.indexOf(contextBoundary, clickedIndex);
  const nextSemicolon = text.indexOf(";", clickedIndex);
  const end = Math.min(
    nextBoundary === -1 ? text.length : nextBoundary,
    nextSemicolon === -1 ? text.length : nextSemicolon + 1
  );
  const indexInBlock = clickedIndex - start;
  const sentence = contextSentenceSegmenter.segment(text.slice(start, end)).containing(indexInBlock);
  if (!sentence) {
    return undefined;
  }

  const words = Array.from(wordSegmenter.segment(sentence.segment)).filter(({ isWordLike }) => isWordLike);
  const indexInSentence = indexInBlock - sentence.index;
  const selectedIndex = words.findIndex(({ index, segment }) =>
    indexInSentence >= index && indexInSentence < index + segment.length
  );
  if (selectedIndex === -1) {
    return undefined;
  }

  return {
    context: sentence.segment.replace(/\s+/gu, " ").trim(),
    contextWords: words.map(({ segment }) => segment),
    wordPosition: selectedIndex + 1,
  };
}

function isInlineContextElement(display) {
  return display === "inline" || display === "contents" || display.startsWith("ruby");
}
