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

function draw(name, { width, height, pixels }) {
  const canvas = find(name);
  canvas.width = width;
  canvas.height = height;
  const data = new Uint8ClampedArray(4 * width * height);
  for (let i = 0; i < width * height; i++) {
    data[4 * i] = data[4 * i + 1] = data[4 * i + 2] = pixels[i];
    data[4 * i + 3] = 255;
  }
  canvas.getContext("2d").putImageData(new ImageData(data, width, height), 0, 0);
}

function showResults(visible) {
  find("results").hidden = !visible;
  if (!visible) {
    find("recovery").hidden = true;
    find("recover").hidden = false;
    find("recover-status").textContent = "Read the hidden data and restore the original from the stego PNG.";
  }
  if (visible) {
    find("results").focus({ preventScroll: true });
    find("results").scrollIntoView({ block: "start" });
  } else if (!find("send").hidden) {
    URL.revokeObjectURL(find("download").href);
    find("send-file").onclick = null;
    find("send").hidden = true;
  }
}

// ---- State ----

let cover = null;
let marked = null; // bytes of an uploaded marked image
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
  find("run").textContent = hiding ? "Hide" : "Extract";
  // Keep the inputs and download name consistent with the running Python job.
  for (const fieldset of find("form").querySelectorAll("fieldset"))
    fieldset.disabled = busy > 0;
  find("recover").disabled = busy > 0;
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

function loadCover(file, name) {
  return work("Reading the image…", async () => {
    showResults(false);
    cover = null;
    find("cover-name").textContent = "No image yet.";
    find("capacity").textContent = "";
    const reply = await python("load", await fileBytes(file));
    if (reply.problem) return say(reply.problem, "problem");
    cover = reply.value;
    const { width, height, changes } = cover;
    const notes = changes.length ? `, ${changes.join(" and ")}` : "";
    find("cover-name").textContent = `${name}: ${width} × ${height} pixels${notes}.`;
    await showCapacity();
  });
}

function showMessage(message, bytes) {
  find("extracted").hidden = false;
  find("extracted-label").textContent = message == null ? "Recovered data" : "Recovered message";
  find("extracted-text").textContent = message == null
    ? `${number.format(bytes)} bytes of binary data.`
    : message || "(Empty message)";
}

function fileName(option) {
  return `marked-${option.textContent.toLowerCase().replace(/\W+/g, "-")}.png`;
}

function prepareSharing(png) {
  const file = new File([png], fileName(find("method").selectedOptions[0]), {
    type: "image/png",
  });
  const files = [file];
  const url = new URL(location.pathname, location.origin);
  url.searchParams.set("extract", method());
  find("recipient").href = url.href;
  find("recipient-method").textContent = methodName();
  find("download").href = URL.createObjectURL(file);
  find("download").download = file.name;
  find("send").hidden = false;
  const status = find("share-status");
  status.textContent = "";
  const button = find("send-file");
  button.hidden = !(navigator.share && navigator.canShare?.({ files }));
  button.onclick = async () => {
    status.textContent = "";
    try {
      await navigator.share({ files, text: `Open this PNG to recover the message at ${url.href}` });
    } catch (error) {
      if (error.name !== "AbortError")
        status.textContent = "Sharing failed. Download the PNG and send it as a file with the recipient link.";
    }
  };
}

find("copy-link").addEventListener("click", async () => {
  const link = find("recipient");
  try {
    await navigator.clipboard.writeText(link.href);
    find("share-status").textContent = "Link copied. Remember to attach the PNG.";
  } catch {
    find("share-status").textContent = `Copy this link manually: ${link.href}`;
  }
});

function hide() {
  return work("Hiding the data…", async () => {
    showResults(false);
    const message = source() === "message" ? find("message").value : null;
    const share = Number(find("share").value) / 100;
    const reply = await python("hide", method(), message, share);
    if (reply.problem) return say(reply.problem, "problem");
    const result = reply.value;
    const pixels = cover.width * cover.height;

    draw("original", cover);
    draw("marked", result.marked);
    find("comparison").hidden = false;
    const share_ = ((100 * result.changed) / pixels).toFixed(1);
    find("fact-bits").textContent =
      `${number.format(result.bits / 8)} bytes (${result.rate.toFixed(3)} bits per pixel)`;
    find("fact-psnr").textContent =
      result.psnr === null || result.psnr === undefined
        ? "∞ dB"
        : `${result.psnr.toFixed(2)} dB`;
    find("fact-changed").textContent = `${share_}% of pixels`;
    find("fact-largest").textContent =
      `${result.largest} grey ${result.largest === 1 ? "level" : "levels"} (of 255)`;

    prepareSharing(result.png);
    showResults(true);
    say("");
  });
}

function showRecovery(value, local) {
  showMessage(local && source() === "random" ? null : value.message, value.bytes);
  find("received-figure").hidden = local;
  if (!local) draw("received", value.marked);
  draw("restored", value.restored);
  find("verification").hidden = !local;
  if (local) {
    find("recovered-psnr").textContent = value.identical
      ? "∞ dB"
      : `${value.psnr.toFixed(2)} dB`;
    find("verdict").textContent = value.identical
      ? "The recovered pixels are byte-for-byte identical to the original."
      : "The recovered pixels differ from the original.";
    find("verdict").dataset.kind = value.identical ? "good" : "problem";
  }
  find("recovery").hidden = false;
}

find("recover").addEventListener("click", () => {
  work("Recovering…", async () => {
    const status = find("recover-status");
    status.textContent = "Recovering…";
    const reply = await python("recover", method());
    say("");
    if (reply.problem) {
      status.textContent = reply.problem;
      return;
    }
    showRecovery(reply.value, true);
    find("recover").hidden = true;
    status.textContent = "";
    find("recovery").focus({ preventScroll: true });
    find("recovery").scrollIntoView({ block: "start" });
  });
});

function reveal() {
  return work("Extracting the hidden data…", async () => {
    showResults(false);
    const reply = await python("reveal", method(), marked);
    if (reply.problem) return say(reply.problem, "problem");
    find("comparison").hidden = true;
    showRecovery(reply.value, false);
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
  await loadCover(await response.blob(), "Sample image");
}

find("cover-file").addEventListener("change", async ({ target }) => {
  if (target.files[0]) await loadCover(target.files[0], target.files[0].name);
});
find("sample").addEventListener("click", () => {
  find("cover-file").value = "";
  work("Loading the sample…", useSample);
});
const recipientMethod = new URLSearchParams(location.search).get("extract");
const methods = Array.from(find("method").options);
if (methods.some((option) => option.value === recipientMethod)) {
  root.querySelector('input[value="reveal"]').checked = true;
  find("method").value = recipientMethod;
}

find("marked-file").addEventListener("change", ({ target }) => {
  const file = target.files[0];
  marked = null;
  showResults(false);
  say("");
  updateControls();
  if (!file) return;
  // A downloaded PNG also works when the sender omitted the link.
  const match = methods.find((option) => fileName(option) === file.name);
  if (match && !recipientMethod) find("method").value = match.value;
  work("Reading the PNG…", async () => {
    marked = await fileBytes(file);
    say("");
  });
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
for (const input of root.querySelectorAll('input[name="source"], [data-ref="share"], [data-ref="message"]'))
  input.addEventListener("input", () => {
    showResults(false);
    updateControls();
  });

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
  if (mode() === "hide") await useSample();
  else say("");
});
