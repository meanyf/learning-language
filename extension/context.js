const contextSentenceSegmenter = new Intl.Segmenter(undefined, { granularity: "sentence" });
const maxContextWords = 15;
const phraseBoundary = /[,，、،;；؛:：.!?。！？…–—]|\s-\s/u;
const contextBoundary = "\u0000";

function getWordContext(textNode, wordOffset) {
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

  const start = text.lastIndexOf(contextBoundary, clickedIndex) + 1;
  const nextBoundary = text.indexOf(contextBoundary, clickedIndex);
  const end = nextBoundary === -1 ? text.length : nextBoundary;
  const sentence = contextSentenceSegmenter.segment(text.slice(start, end))
    .containing(clickedIndex - start);
  if (!sentence) {
    return undefined;
  }
  return limitContext(sentence.segment, clickedIndex - start - sentence.index)
    .replace(/\s+/gu, " ").trim() || undefined;
}

function isInlineContextElement(display) {
  return display === "inline" || display === "contents" || display.startsWith("ruby");
}

function limitContext(sentence, clickedIndex) {
  const words = Array.from(wordSegmenter.segment(sentence)).filter((word) => word.isWordLike);
  if (words.length <= maxContextWords) {
    return sentence;
  }

  const clickedWord = words.findIndex(({ index, segment }) =>
    clickedIndex >= index && clickedIndex < index + segment.length
  );
  if (clickedWord === -1) {
    return "";
  }

  function hasBoundaryBefore(index) {
    const previous = words[index - 1];
    return phraseBoundary.test(sentence.slice(previous.index + previous.segment.length, words[index].index));
  }

  let first = clickedWord;
  let last = clickedWord;
  while (first > 0 && !hasBoundaryBefore(first)) {
    first--;
  }
  while (last + 1 < words.length && !hasBoundaryBefore(last + 1)) {
    last++;
  }

  if (last - first + 1 > maxContextWords) {
    const halfWindow = Math.floor(maxContextWords / 2);
    first = Math.max(first, Math.min(clickedWord - halfWindow, last - maxContextWords + 1));
    last = first + maxContextWords - 1;
  }

  const lastWord = words[last];
  const start = first === 0 ? 0 : words[first].index;
  const end = last === words.length - 1 ? sentence.length : lastWord.index + lastWord.segment.length;
  return sentence.slice(start, end);
}
