const wordSegmenter = new Intl.Segmenter(undefined, { granularity: "word" });

document.addEventListener("click", ({ clientX, clientY }) => {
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
      return;
    }
  }
}, { capture: true });
