function createWordSetPicker(requestId, onResize) {
  const picker = document.createElement("div");
  picker.className = "word-set-picker";

  const openButton = document.createElement("button");
  openButton.type = "button";
  openButton.textContent = "Добавить в набор";
  const select = document.createElement("select");
  select.setAttribute("aria-label", "Набор слов");
  select.hidden = true;
  const addButton = document.createElement("button");
  addButton.type = "button";
  addButton.textContent = "Добавить";
  addButton.hidden = true;
  addButton.disabled = true;
  const status = document.createElement("p");
  status.setAttribute("role", "status");

  openButton.addEventListener("click", async () => {
    openButton.disabled = true;
    status.textContent = "Загружаем наборы…";
    onResize();
    try {
      const result = await chrome.runtime.sendMessage({ type: "list-word-sets" });
      if (!result?.ok) {
        throw new Error("Word sets request failed");
      }
      if (result.sets.length === 0) {
        status.textContent = "Наборов пока нет. Создайте набор через иконку расширения.";
        openButton.textContent = "Обновить список";
        return;
      }
      select.replaceChildren(new Option("Выберите набор", ""));
      for (const { id, name } of result.sets) {
        const duplicateName = result.sets.some((set) => set.id !== id && set.name === name);
        select.add(new Option(duplicateName ? `${name} (№${id})` : name, String(id)));
      }
      openButton.hidden = true;
      select.hidden = false;
      addButton.hidden = false;
      status.textContent = "";
      select.focus();
    } catch {
      status.textContent = "Не удалось загрузить наборы.";
      openButton.textContent = "Повторить";
    } finally {
      openButton.disabled = false;
      onResize();
    }
  });

  select.addEventListener("change", () => {
    addButton.disabled = !select.value;
    status.textContent = "";
    onResize();
  });

  addButton.addEventListener("click", async () => {
    const option = select.selectedOptions[0];
    if (!option?.value) {
      return;
    }
    select.disabled = true;
    addButton.disabled = true;
    status.textContent = "Добавляем…";
    onResize();
    try {
      const result = await chrome.runtime.sendMessage({
        type: "add-translation-to-set", setId: Number(option.value), requestId,
      });
      if (!result?.ok) {
        throw new Error("Word set membership request failed");
      }
      option.disabled = true;
      select.value = "";
      status.textContent = `Добавлено в «${option.text}».`;
    } catch {
      status.textContent = "Не удалось добавить слово. Попробуйте ещё раз.";
    } finally {
      select.disabled = false;
      addButton.disabled = !select.value;
      onResize();
    }
  });

  picker.append(openButton, select, addButton, status);
  return picker;
}
