const setSelect = document.querySelector("#word-set");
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
const position = document.querySelector("#position");
const previousButton = document.querySelector("#previous");
const nextButton = document.querySelector("#next");

let cards = [];
let currentIndex = 0;
let loadId = 0;
let utterance = null;

speakButton.hidden = !window.speechSynthesis || !window.SpeechSynthesisUtterance;

function stopSpeech() {
  if (utterance) {
    utterance = null;
    window.speechSynthesis.cancel();
  }
  speechStatus.hidden = true;
  speechStatus.textContent = "";
}

function speakTerm() {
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
        ? "В Chrome нет доступного голоса для этого языка."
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
  stopSpeech();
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
  study.hidden = false;
}

async function loadCards() {
  const requestId = ++loadId;
  stopSpeech();
  study.hidden = true;
  if (!setSelect.value) {
    showStatus("");
    return;
  }

  showStatus("Загружаем карточки…");
  try {
    const result = await chrome.runtime.sendMessage({ type: "list-word-set-words", setId: Number(setSelect.value) });
    if (requestId !== loadId) {
      return;
    }
    if (!result?.ok) {
      throw new Error("Word set request failed");
    }
    if (result.words.length === 0) {
      showStatus("В этом наборе пока нет слов.");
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
    const result = await chrome.runtime.sendMessage({ type: "list-word-sets" });
    if (!result?.ok) {
      throw new Error("Word sets request failed");
    }
    if (result.sets.length === 0) {
      showStatus("Создайте набор через меню расширения.");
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
