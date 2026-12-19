const add = document.getElementById("add-line");
if (add) {
  const count = document.getElementById("id_items-TOTAL_FORMS");
  const template = document.getElementById("line-template");
  const lines = document.getElementById("lines");
  add.addEventListener("click", () => {
    if (Number(count.value) >= 100) return;
    const fragment = template.content.cloneNode(true);
    fragment.querySelectorAll("*").forEach(node => {
      for (const attr of node.attributes) {
        attr.value = attr.value.replaceAll("__prefix__", count.value);
      }
    });
    lines.append(fragment);
    count.value = Number(count.value) + 1;
    lines.lastElementChild.querySelector("select").focus();
    add.disabled = Number(count.value) >= 100;
  });
}
