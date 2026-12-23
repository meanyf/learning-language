const wordsUrl = "http://127.0.0.1:8000/words";

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (message?.type !== "save-word") {
    return;
  }

  fetch(wordsUrl, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      word: message.word,
      source_language: message.sourceLanguage,
    }),
    credentials: "omit",
    redirect: "error",
    signal: AbortSignal.timeout(10000),
  }).then(
    (response) => sendResponse({ ok: response.status === 201 }),
    () => sendResponse({ ok: false })
  );

  return true;
});
