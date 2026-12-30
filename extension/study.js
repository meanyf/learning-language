const setSelect = document.querySelector("#word-set");
const modeControls = document.querySelector("#study-mode");
const allModeButton = document.querySelector("#all-mode");
const reviewModeButton = document.querySelector("#review-mode");
const statusMessage = document.querySelector("#status");
const retryButton = document.querySelector("#retry");
const study = document.querySelector("#study");
const term = document.querySelector("#term");
const ipa = document.querySelector("#ipa");
const speakButton = document.querySelector("#speak");
const speechStatus = document.querySelector("#speech-status");
const revealButton = document.querySelector("#reveal");
const answer = document.querySelector("#answer");
const translation = document.querySelector("#translation");
const example = document.querySelector("#example");
const exampleText = document.querySelector("#example-text");
const exampleTranslation = document.querySelector("#example-translation");
const reviewControls = document.querySelector("#review-controls");
const reviewOptions = document.querySelector("#review-options");
const reviewStatus = document.querySelector("#review-status");
const position = document.querySelector("#position");
const previousButton = document.querySelector("#previous");
const nextButton = document.querySelector("#next");
const inExtension = window.location.protocol === "chrome-extension:";

let cards = [];
let currentIndex = 0;
let loadId = 0;
let utterance = null;
let reviewMode = false;

speakButton.hidden = !window.speechSynthesis || !window.SpeechSynthesisUtterance;

async function requestStudy(message, path, dataKey) {
  if (inExtension) {
    return chrome.runtime.sendMessage(message);
  }

  const options = { cache: "no-store" };
  if (message.type === "submit-review") {
    options.method = "POST";
    options.headers = { "Content-Type": "application/json" };
    options.body = JSON.stringify({ choice: message.choice });
  }
  const response = await fetch(path, options);
  if (response.ok && dataKey) {
    return { ok: true, [dataKey]: await response.json() };
  }
  return { ok: response.ok, stale: response.status === 404 || response.status === 409 };
}

function stopSpeech() {
  if (utterance) {
    utterance = null;
    window.speechSynthesis.cancel();
  }
  speechStatus.hidden = true;
  speechStatus.textContent = "";
}

function speakTerm() {
  if (speakButton.hidden) {
    return;
  }
  stopSpeech();
  const speech = new SpeechSynthesisUtterance(term.textContent);
  speech.lang = term.lang === "und" ? navigator.language : term.lang;
  speech.onend = () => {
    if (utterance === speech) {
      utterance = null;
    }
  };
  speech.onerror = (event) => {
    if (utterance === speech) {
      utterance = null;
      speechStatus.hidden = false;
      speechStatus.textContent = event.error === "language-unavailable" || event.error === "voice-unavailable"
        ? "В браузере нет доступного голоса для этого языка."
        : "Не удалось произнести слово.";
    }
  };
  utterance = speech;
  window.speechSynthesis.speak(speech);
}

function showStatus(message, retry = null) {
  statusMessage.textContent = message;
  retryButton.hidden = retry === null;
  retryButton.onclick = retry;
}

function showAnswer(visible) {
  answer.hidden = !visible;
  revealButton.setAttribute("aria-expanded", String(visible));
  revealButton.textContent = visible ? "Скрыть перевод" : "Показать перевод";
}

function showCard() {
  const card = cards[currentIndex];
  showAnswer(false);
  term.textContent = card.lemma || card.word;
  term.lang = card.source_language;
  ipa.textContent = card.ipa ? `/${card.ipa}/` : "";
  ipa.hidden = !card.ipa;
  translation.textContent = card.translation ?? "Перевод пока недоступен.";
  exampleText.textContent = card.example ?? card.context ?? "";
  exampleText.lang = card.source_language;
  exampleTranslation.textContent = (card.example ? card.example_translation : card.context_translation) ?? "";
  example.hidden = !exampleText.textContent;
  position.textContent = `${currentIndex + 1} из ${cards.length}`;
  previousButton.disabled = currentIndex === 0;
  nextButton.disabled = currentIndex === cards.length - 1;
  previousButton.hidden = reviewMode;
  nextButton.hidden = reviewMode;
  reviewControls.hidden = !reviewMode;
  reviewOptions.disabled = false;
  reviewStatus.textContent = "";
  if (reviewMode) {
    renderReviewOptions(card);
  }
  study.hidden = false;
  speakTerm();
}

function renderReviewOptions(card) {
  const finalReview = card.review_options.includes("learned");
  reviewOptions.replaceChildren(...card.review_options.map((choice) => {
    const button = document.createElement("button");
    button.type = "button";
    if (choice === "learned") {
      button.textContent = "Выучено";
    } else if (choice === 1) {
      button.textContent = finalReview ? "Повторить завтра" : "Через 1 день";
    } else {
      button.textContent = `Через ${choice} ${choice === 3 ? "дня" : "дней"}`;
    }
    button.addEventListener("click", () => submitCardReview(card.id, choice));
    return button;
  }));
}

async function submitCardReview(wordId, choice) {
  if (reviewOptions.disabled) {
    return;
  }
  const requestId = loadId;
  reviewOptions.disabled = true;
  reviewStatus.textContent = "Сохраняем ответ…";
  try {
    const setId = Number(setSelect.value);
    const result = await requestStudy(
      { type: "submit-review", setId, wordId, choice }, `/word-sets/${setId}/words/${wordId}/review`,
    );
    if (requestId !== loadId) {
      return;
    }
    if (result?.stale) {
      await loadCards();
      return;
    }
    if (!result?.ok) {
      throw new Error("Review request failed");
    }
    currentIndex += 1;
    if (currentIndex < cards.length) {
      showCard();
      revealButton.focus();
    } else {
      stopSpeech();
      study.hidden = true;
      showStatus("На сегодня всё повторено.");
      reviewModeButton.focus();
    }
  } catch {
    if (requestId === loadId) {
      reviewStatus.textContent = "Не удалось сохранить ответ. Попробуйте ещё раз.";
      reviewOptions.disabled = false;
    }
  }
}

function setReviewMode(enabled) {
  if (reviewMode === enabled) {
    return;
  }
  reviewMode = enabled;
  allModeButton.setAttribute("aria-pressed", String(!enabled));
  reviewModeButton.setAttribute("aria-pressed", String(enabled));
  void loadCards();
}

async function loadCards() {
  const requestId = ++loadId;
  stopSpeech();
  study.hidden = true;
  modeControls.hidden = !setSelect.value;
  if (!setSelect.value) {
    showStatus("");
    return;
  }

  showStatus("Загружаем карточки…");
  try {
    const setId = Number(setSelect.value);
    const collection = reviewMode ? "reviews" : "words";
    const result = await requestStudy(
      { type: `list-word-set-${collection}`, setId }, `/word-sets/${setId}/${collection}`, "words",
    );
    if (requestId !== loadId) {
      return;
    }
    if (!result?.ok) {
      throw new Error("Word set request failed");
    }
    if (result.words.length === 0) {
      showStatus(reviewMode ? "Сейчас нет карточек для повторения." : "В этом наборе пока нет слов.");
      return;
    }
    cards = result.words;
    currentIndex = 0;
    showStatus("");
    showCard();
  } catch {
    if (requestId === loadId) {
      showStatus("Не удалось загрузить карточки.", loadCards);
    }
  }
}

async function loadSets() {
  showStatus("Загружаем наборы…");
  try {
    const result = await requestStudy({ type: "list-word-sets" }, "/word-sets", "sets");
    if (!result?.ok) {
      throw new Error("Word sets request failed");
    }
    if (result.sets.length === 0) {
      showStatus(inExtension ? "Создайте набор через меню расширения." : "Наборов пока нет.");
      return;
    }
    for (const { id, name } of result.sets) {
      const duplicateName = result.sets.some((set) => set.id !== id && set.name === name);
      setSelect.add(new Option(duplicateName ? `${name} (№${id})` : name, String(id)));
    }
    setSelect.disabled = false;
    showStatus("");
  } catch {
    showStatus("Не удалось загрузить наборы.", loadSets);
  }
}

setSelect.addEventListener("change", loadCards);
allModeButton.addEventListener("click", () => setReviewMode(false));
reviewModeButton.addEventListener("click", () => setReviewMode(true));
speakButton.addEventListener("click", speakTerm);
revealButton.addEventListener("click", () => showAnswer(answer.hidden));
previousButton.addEventListener("click", () => {
  currentIndex -= 1;
  showCard();
});
nextButton.addEventListener("click", () => {
  currentIndex += 1;
  showCard();
});

loadSets();
