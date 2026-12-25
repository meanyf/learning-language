const apiUrl = "http://127.0.0.1:8000";
const translationsUrl = `${apiUrl}/translation-requests`;
const wordSetsUrl = `${apiUrl}/word-sets`;

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  let request;
  switch (message?.type) {
    case "request-translation":
      request = requestTranslation(message);
      break;
    case "get-translation":
      request = getTranslation(message.requestId);
      break;
    case "list-word-sets":
      request = listWordSets();
      break;
    case "list-word-set-words":
      request = listWordSetCards(message.setId, "words");
      break;
    case "list-word-set-reviews":
      request = listWordSetCards(message.setId, "reviews");
      break;
    case "submit-review":
      request = submitReview(message.setId, message.wordId, message.choice);
      break;
    case "create-word-set":
      request = createWordSet(message.name);
      break;
    case "add-translation-to-set":
      request = addTranslationToSet(message.setId, message.requestId);
      break;
    default:
      return;
  }
  request.then(sendResponse, () => sendResponse({ ok: false }));
  return true;
});

function apiFetch(url, options) {
  return fetch(url, {
    credentials: "omit",
    redirect: "error",
    signal: AbortSignal.timeout(10000),
    ...options,
  });
}

function isValidId(id) {
  return Number.isSafeInteger(id) && id > 0;
}

async function getSourceLanguage({ sourceLanguage, context }) {
  if (sourceLanguage && sourceLanguage.toLowerCase() !== "und") {
    return sourceLanguage;
  }
  if (context) {
    try {
      const { isReliable, languages } = await chrome.i18n.detectLanguage(context);
      if (isReliable && languages[0]?.language) {
        return languages[0].language;
      }
    } catch (error) {
      console.warn("Could not detect the source language", error);
    }
  }
  return "und";
}

async function requestTranslation(message) {
  const sourceLanguage = await getSourceLanguage(message);
  const response = await apiFetch(translationsUrl, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      word: message.word,
      source_language: sourceLanguage,
      context: message.context,
      context_words: message.contextWords,
      word_position: message.wordPosition,
    }),
  });
  if (response.status !== 201) {
    return { ok: false };
  }
  const { id } = await response.json();
  return { ok: isValidId(id), requestId: id };
}

async function getTranslation(requestId) {
  if (!isValidId(requestId)) {
    return { ok: false };
  }
  const response = await apiFetch(`${translationsUrl}/${requestId}`);
  if (!response.ok) {
    return { ok: false };
  }
  const { status, translation, lemma, example, example_translation } = await response.json();
  return {
    ok: status === "pending" || status === "failed" || (status === "ready" && typeof translation === "string"),
    status,
    translation,
    lemma,
    context: example,
    contextTranslation: example_translation,
  };
}

async function listWordSets() {
  const response = await apiFetch(wordSetsUrl);
  if (!response.ok) {
    return { ok: false };
  }
  const sets = await response.json();
  const ok = Array.isArray(sets) && sets.every((set) =>
    isValidId(set?.id) && typeof set.name === "string"
  );
  return { ok, sets };
}

async function listWordSetCards(setId, collection) {
  if (!isValidId(setId)) {
    return { ok: false };
  }
  const response = await apiFetch(`${wordSetsUrl}/${setId}/${collection}`);
  if (!response.ok) {
    return { ok: false };
  }
  const words = await response.json();
  const ok = Array.isArray(words) && words.every((word) =>
    isValidId(word?.id) && typeof word.word === "string" &&
    (collection !== "reviews" || (Array.isArray(word.review_options) && word.review_options.length > 0 &&
      word.review_options.every(isReviewChoice)))
  );
  return { ok, words };
}

function isReviewChoice(choice) {
  return choice === "learned" || (Number.isSafeInteger(choice) && choice > 0);
}

async function submitReview(setId, wordId, choice) {
  if (!isValidId(setId) || !isValidId(wordId) || !isReviewChoice(choice)) {
    return { ok: false };
  }
  const response = await apiFetch(`${wordSetsUrl}/${setId}/words/${wordId}/review`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ choice }),
  });
  return { ok: response.ok, stale: response.status === 404 || response.status === 409 };
}

async function createWordSet(name) {
  const response = await apiFetch(wordSetsUrl, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name }),
  });
  if (response.status !== 201) {
    return { ok: false };
  }
  const set = await response.json();
  return { ok: isValidId(set?.id) && typeof set.name === "string", set };
}

async function addTranslationToSet(setId, requestId) {
  if (!isValidId(setId) || !isValidId(requestId)) {
    return { ok: false };
  }
  const response = await apiFetch(`${wordSetsUrl}/${setId}/words`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ request_id: requestId }),
  });
  if (response.status === 404) {
    const error = await response.json().catch(() => null);
    return { ok: false, setMissing: error?.detail === "Word set not found" };
  }
  return { ok: response.ok };
}
