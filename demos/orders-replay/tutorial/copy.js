for (const button of document.querySelectorAll(".copy")) {
  button.addEventListener("click", async () => {
    const block = button.previousElementSibling;
    const status = button.parentElement.nextElementSibling;
    try {
      await navigator.clipboard.writeText(block.textContent);
      status.textContent = "Copied";
    } catch {
      const range = document.createRange();
      range.selectNodeContents(block);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      status.textContent = "Selected. Press ⌘C or Ctrl+C to copy.";
    }
  });
}
