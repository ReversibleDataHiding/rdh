// Runs the library with Pyodide, away from the page so that it stays responsive.
import { loadPyodide } from "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs";

async function read(name) {
  const response = await fetch(new URL(name, import.meta.url));
  if (!response.ok) throw new Error(`${name}: HTTP ${response.status}`);
  return response;
}

async function start() {
  const [pyodide, wheel, source] = await Promise.all([
    loadPyodide(),
    read("rdh.whl").then((response) => response.arrayBuffer()),
    read("demo.py").then((response) => response.text()),
  ]);
  await pyodide.loadPackage(["numpy", "pillow"]);
  pyodide.unpackArchive(wheel, "wheel");
  pyodide.runPython(source);
  return pyodide;
}

const ready = start();
ready.then(
  () => postMessage({ id: "ready" }),
  (error) => postMessage({ id: "ready", failure: String(error) }),
);

self.onmessage = async ({ data: { id, name, args } }) => {
  try {
    const pyodide = await ready;
    const call = pyodide.globals.get("call");
    const values = args.map((value) =>
      value instanceof Uint8Array ? pyodide.toPy(value).tobytes() : (value ?? undefined),
    );
    const result = call(name, ...values);
    const plain = result.toJs({ dict_converter: Object.fromEntries });
    result.destroy();
    call.destroy();
    postMessage({ id, ...plain });
  } catch (error) {
    postMessage({ id, failure: String(error) });
  }
};
