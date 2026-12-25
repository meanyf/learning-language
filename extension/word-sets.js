const activeWordSetKey = "activeWordSetId";

function createWordSetPicker(requestId, onResize, onAdded) {
  const picker = document.createElement("div");
  picker.className = "word-set-picker";

  const select = document.createElement("select");
  select.setAttribute("aria-label", "Набор слов");
  const placeholder = new Option("Выберите набор", "");
  placeholder.disabled = true;
  select.add(placeholder);
  const addButton = document.createElement("button");
  addButton.type = "button";
  const status = document.createElement("p");
  status.setAttribute("role", "status");

  let activeSetId = "";
  let busy = false;

  function updateControls() {
    const hasSets = select.options.length > 1;
    select.disabled = busy || !hasSets;
    addButton.textContent = busy || hasSets ? "Добавить" : "Обновить список";
    addButton.disabled = busy || (hasSets && !activeSetId);
    onResize();
  }

  async function loadSets() {
    busy = true;
    status.textContent = "Загружаем наборы…";
    updateControls();
    try {
      const [result, storage] = await Promise.all([
        chrome.runtime.sendMessage({ type: "list-word-sets" }),
        chrome.storage.local.get(activeWordSetKey),
      ]);
      if (!result?.ok) {
        throw new Error("Word sets request failed");
      }
      const options = result.sets.map(({ id, name }) => {
        const duplicateName = result.sets.some((set) => set.id !== id && set.name === name);
        return new Option(duplicateName ? `${name} (№${id})` : name, String(id));
      });
      select.replaceChildren(placeholder, ...options);
      const savedId = String(storage[activeWordSetKey]);
      activeSetId = options.some((option) => option.value === savedId) ? savedId : "";
      select.value = activeSetId;
      status.textContent = options.length ? "" : "Наборов пока нет. Создайте набор через иконку расширения.";
    } catch {
      status.textContent = "Не удалось загрузить наборы.";
    } finally {
      busy = false;
      updateControls();
    }
  }

  select.addEventListener("change", async () => {
    const setId = select.value;
    busy = true;
    updateControls();
    try {
      await chrome.storage.local.set({ [activeWordSetKey]: Number(setId) });
      activeSetId = setId;
      status.textContent = "";
    } catch {
      select.value = activeSetId;
      status.textContent = "Не удалось запомнить набор. Попробуйте ещё раз.";
    } finally {
      busy = false;
      updateControls();
    }
  });

  addButton.addEventListener("click", async () => {
    if (select.options.length === 1) {
      await loadSets();
      return;
    }
    const option = select.selectedOptions[0];
    const setId = activeSetId;
    busy = true;
    status.textContent = "Добавляем…";
    updateControls();
    try {
      const result = await chrome.runtime.sendMessage({ type: "add-translation-to-set", setId: Number(setId), requestId });
      if (result?.setMissing) {
        option.remove();
        activeSetId = "";
        select.value = "";
        status.textContent = select.options.length > 1
          ? "Этот набор больше недоступен. Выберите другой."
          : "Этот набор больше недоступен. Создайте набор через иконку расширения.";
      } else if (result?.ok) {
        onAdded();
      } else {
        throw new Error("Word set membership request failed");
      }
    } catch {
      status.textContent = "Не удалось добавить слово. Попробуйте ещё раз.";
    } finally {
      busy = false;
      updateControls();
    }
  });

  picker.append(addButton, select, status);
  void loadSets();
  return picker;
}
