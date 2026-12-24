const widget = document.querySelector("#kodak-explorer");
const [photo, rate] = widget.querySelectorAll("select");
const table = widget.querySelector("tbody");
const label = widget.querySelector("caption");

function render(rows) {
  const cases = rows.filter(r => r.image === photo.value && r.target_bpp === rate.value);
  label.textContent = `${cases.length ? cases[0].requested_bits : 0} payload bits · ${cases.filter(r => r.fits === "1").length} of 4 methods fit`;
  table.replaceChildren();
  for (const r of cases) {
    const tr = table.insertRow();
    tr.insertCell().textContent = r.method.replace(/([a-z])([A-Z])/g, "$1 $2");
    tr.insertCell().textContent = Number(r.capacity_bits).toLocaleString("en");
    if (r.fits === "0") {
      const cell = tr.insertCell();
      cell.colSpan = 3;
      cell.textContent = "Exceeds capacity";
      continue;
    }
    const cell = tr.insertCell();
    const bar = document.createElement("meter");
    bar.min = 0;
    bar.max = 90;
    bar.value = Number(r.psnr_db);
    bar.setAttribute("aria-label", "PSNR in dB");
    cell.append(bar, " ", bar.value.toFixed(2));
    tr.insertCell().textContent = Number(r.ssim).toFixed(5);
    tr.insertCell().textContent = Number(r.changed_pct).toFixed(2) + "%";
  }
}

try {
  const response = await fetch(new URL("kodak.csv", import.meta.url));
  if (!response.ok) throw new Error("Cannot load measurements");
  // The generated CSV has only numeric fields, identifiers and hashes.
  const [header, ...lines] = (await response.text()).trim().split(/\r?\n/);
  const fields = header.split(",");
  const rows = lines.map(line => Object.fromEntries(
    line.split(",").map((value, i) => [fields[i], value])
  ));
  for (const id of new Set(rows.map(r => r.image))) photo.add(new Option(id, id));
  for (const bpp of new Set(rows.map(r => r.target_bpp))) rate.add(new Option(bpp, bpp));
  rate.value = "0.1";
  widget.addEventListener("change", () => render(rows));
  widget.hidden = false;
  render(rows);
} catch {
  widget.replaceChildren("The interactive table is unavailable. Use the CSV below.");
  widget.hidden = false;
}
