const root = document.getElementById("rdh-demo");
const find = (name) => root.querySelector(`[data-ref="${name}"]`);
const number = new Intl.NumberFormat("en");

// ---- Python worker ----

const worker = new Worker(new URL("worker.js", import.meta.url), { type: "module" });
const waiting = new Map();
let nextId = 0;

const started = new Promise((resolve, reject) => {
  waiting.set("ready", (reply) =>
    reply.failure ? reject(new Error(reply.failure)) : resolve(),
  );
  worker.onerror = (event) => reject(new Error(event.message || "the worker failed"));
});

worker.onmessage = ({ data }) => {
  waiting.get(data.id)?.(data);
  waiting.delete(data.id);
};

function python(name, ...args) {
  return new Promise((resolve, reject) => {
    const id = nextId++;
    waiting.set(id, (reply) =>
      reply.failure ? reject(new Error(reply.failure)) : resolve(reply),
    );
    worker.postMessage({ id, name, args });
  });
}

// ---- Display ----

function say(text, kind = "") {
  const status = find("status");
  status.textContent = text;
  status.dataset.kind = kind;
}

function draw(name, { width, height, pixels }, colour) {
  const canvas = find(name);
  canvas.width = width;
  canvas.height = height;
  const data = new Uint8ClampedArray(4 * width * height);
  for (let i = 0; i < width * height; i++) {
    const rgb = colour ? colour(i) : [pixels[i], pixels[i], pixels[i]];
    data.set(rgb, 4 * i);
    data[4 * i + 3] = 255;
  }
  canvas.getContext("2d").putImageData(new ImageData(data, width, height), 0, 0);
}

function drawChanges(cover, marked, largest) {
  // Unchanged pixels are near black. Even a change of 1 must be easy to see.
  const strength = (change) => 0.55 + (0.45 * Math.abs(change)) / Math.max(1, largest);
  draw("changes", marked, (i) => {
    const change = marked.pixels[i] - cover.pixels[i];
    if (change === 0) return [24, 26, 30];
    const base = change > 0 ? [255, 176, 64] : [86, 180, 255];
    return base.map((channel) => channel * strength(change));
  });
}

function showResults(visible) {
  find("results").hidden = !visible;
}

// ---- State ----

let cover = null;
let marked = null; // bytes of an uploaded marked image
let download = null;
let busy = 0;

const mode = () => root.querySelector('input[name="mode"]:checked').value;
const source = () => root.querySelector('input[name="source"]:checked').value;
const method = () => find("method").value;
const methodName = () => find("method").selectedOptions[0].textContent;

function updateControls() {
  const hiding = mode() === "hide";
  for (const element of root.querySelectorAll("[data-mode]"))
    element.hidden = element.dataset.mode !== mode();
  find("message-row").hidden = !hiding || source() !== "message";
  find("share-row").hidden = !hiding || source() !== "random";
  find("share-value").textContent = `${find("share").value}%`;
  find("run").textContent = hiding ? "Hide and recover" : "Extract";
  find("run").disabled = busy > 0 || !(hiding ? cover : marked);
}

async function work(text, task) {
  busy++;
  root.setAttribute("aria-busy", "true");
  say(text);
  updateControls();
  try {
    await task();
  } catch (error) {
    console.error(error);
    say("Something went wrong. Reload the page to try again.", "problem");
  } finally {
    busy--;
    if (!busy) root.removeAttribute("aria-busy");
    updateControls();
  }
}

async function showCapacity() {
  const reply = await python("capacity", method());
  if (reply.problem) return say(reply.problem, "problem");
  const bytes = Math.floor(reply.value / 8);
  find("capacity").textContent = bytes
    ? `This image can hold ${number.format(bytes)} bytes with this method.`
    : "This image can hold nothing with this method. Try another one.";
  say("");
}

function loadCover(bytes, name) {
  return work("Reading the image…", async () => {
    showResults(false);
    const reply = await python("load", bytes);
    if (reply.problem) return say(reply.problem, "problem");
    cover = reply.value;
    const { width, height, changes } = cover;
    const notes = changes.length ? `, ${changes.join(" and ")}` : "";
    find("cover-name").textContent = `${name}: ${width} × ${height} pixels${notes}.`;
    await showCapacity();
  });
}

function hide() {
  return work("Hiding the data and recovering the original…", async () => {
    showResults(false);
    const message = source() === "message" ? find("message").value : null;
    const share = Number(find("share").value) / 100;
    const reply = await python("hide", method(), message, share);
    if (reply.problem) return say(reply.problem, "problem");
    const result = reply.value;
    const pixels = cover.width * cover.height;

    draw("original", cover);
    draw("marked", result.marked);
    drawChanges(cover, result.marked, result.largest);
    draw("restored", result.restored);
    find("figure-original").hidden = find("figure-changes").hidden = false;
    find("extracted").hidden = true;

    const exact = result.different === 0 && result.payloadMatches;
    find("verdict").textContent = exact
      ? `Recovered exactly: all ${number.format(pixels)} pixels and the hidden data match.`
      : `Recovery failed: ${number.format(result.different)} pixels differ.`;
    find("verdict").dataset.kind = exact ? "good" : "problem";

    const share_ = ((100 * result.changed) / pixels).toFixed(1);
    find("facts").hidden = false;
    find("fact-bits").textContent =
      `${number.format(result.bits / 8)} bytes (${result.rate.toFixed(3)} bits per pixel)`;
    find("fact-psnr").textContent =
      result.psnr === null || result.psnr === undefined
        ? "Identical"
        : `${result.psnr.toFixed(2)} dB`;
    find("fact-changed").textContent = `${share_}% of pixels`;
    find("fact-largest").textContent =
      `${result.largest} grey ${result.largest === 1 ? "level" : "levels"} (of 255)`;

    if (download) URL.revokeObjectURL(download);
    download = URL.createObjectURL(new Blob([result.png], { type: "image/png" }));
    find("download").href = download;
    find("download").download = `marked-${methodName().toLowerCase().replace(/\W+/g, "-")}.png`;
    find("download").hidden = false;
    showResults(true);
    say("");
  });
}

function reveal() {
  return work("Extracting the hidden data…", async () => {
    showResults(false);
    const reply = await python("reveal", method(), marked);
    if (reply.problem) return say(reply.problem, "problem");
    const { value } = reply;
    draw("marked", value.marked);
    draw("restored", value.restored);
    find("figure-original").hidden = find("figure-changes").hidden = true;
    find("facts").hidden = find("download").hidden = true;
    find("verdict").textContent = "Hidden data found, and the original image restored.";
    find("verdict").dataset.kind = "good";
    find("extracted").hidden = false;
    find("extracted-text").textContent =
      value.message ?? `${number.format(value.bytes)} bytes that are not text.`;
    showResults(true);
    say("");
  });
}

// ---- Events ----

async function fileBytes(file) {
  return new Uint8Array(await file.arrayBuffer());
}

async function useSample() {
  const response = await fetch(new URL("sample.png", import.meta.url));
  if (!response.ok) throw new Error(`sample.png: HTTP ${response.status}`);
  await loadCover(new Uint8Array(await response.arrayBuffer()), "Sample image");
}

find("cover-file").addEventListener("change", async ({ target }) => {
  if (target.files[0]) await loadCover(await fileBytes(target.files[0]), target.files[0].name);
});
find("sample").addEventListener("click", () => {
  find("cover-file").value = "";
  useSample();
});
find("marked-file").addEventListener("change", async ({ target }) => {
  marked = target.files[0] ? await fileBytes(target.files[0]) : null;
  showResults(false);
  say("");
  updateControls();
});
find("method").addEventListener("change", () => {
  showResults(false);
  if (mode() === "hide" && cover) work("Measuring the capacity…", showCapacity);
});
find("form").addEventListener("submit", (event) => {
  event.preventDefault();
  if (!find("run").disabled) (mode() === "hide" ? hide : reveal)();
});
for (const input of root.querySelectorAll('input[name="mode"]'))
  input.addEventListener("change", () => {
    showResults(false);
    say("");
    updateControls();
    if (mode() === "hide" && cover) work("Measuring the capacity…", showCapacity);
  });
for (const input of root.querySelectorAll('input[name="source"], [data-ref="share"]'))
  input.addEventListener("input", updateControls);

updateControls();
work("Loading Python, about 15 MB on the first visit…", async () => {
  try {
    await started;
  } catch (error) {
    console.error(error);
    find("form").inert = true;
    say("The demo could not start. Check your connection and reload the page.", "problem");
    return;
  }
  await useSample();
});
