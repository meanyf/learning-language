const form = document.querySelector("form");
const input = form.elements.name;
const button = form.querySelector("button");
const statusMessage = document.querySelector('[role="status"]');

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const name = input.value.trim();
  if (!name) {
    statusMessage.textContent = "Введите название набора.";
    input.focus();
    return;
  }

  input.disabled = true;
  button.disabled = true;
  statusMessage.textContent = "Создаём набор…";
  try {
    const result = await chrome.runtime.sendMessage({ type: "create-word-set", name });
    if (!result?.ok) {
      throw new Error("Word set creation request failed");
    }
    form.reset();
    statusMessage.textContent = `Набор «${result.set.name}» создан.`;
  } catch {
    statusMessage.textContent = "Не удалось создать набор. Попробуйте ещё раз.";
  } finally {
    input.disabled = false;
    button.disabled = false;
    input.focus();
  }
});
