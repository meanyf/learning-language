const wordsUrl = "http://127.0.0.1:8000/words";

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (message?.type !== "save-word" && message?.type !== "get-translation") {
    return;
  }

  const request = message.type === "save-word" ? saveWord(message) : getTranslation(message.wordId);
  request.then(sendResponse, () => sendResponse({ ok: false }));
  return true;
});

async function saveWord(message) {
  const response = await fetch(wordsUrl, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      word: message.word,
      source_language: message.sourceLanguage,
      context: message.context,
    }),
    credentials: "omit",
    redirect: "error",
    signal: AbortSignal.timeout(10000),
  });
  if (response.status !== 201) {
    return { ok: false };
  }
  const { id } = await response.json();
  return { ok: Number.isSafeInteger(id) && id > 0, wordId: id };
}

async function getTranslation(wordId) {
  if (!Number.isSafeInteger(wordId) || wordId <= 0) {
    return { ok: false };
  }
  const response = await fetch(`${wordsUrl}/${wordId}/translation`, {
    credentials: "omit",
    redirect: "error",
    signal: AbortSignal.timeout(10000),
  });
  if (!response.ok) {
    return { ok: false };
  }
  const { translation, lemma, context, context_translation } = await response.json();
  return {
    ok: translation === null || typeof translation === "string",
    translation,
    lemma,
    context,
    contextTranslation: context_translation,
  };
}
