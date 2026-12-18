// Runs a WebAssembly program for play-core.js: its output is posted as it is written, then its exit status.
const loading = import("./wasi.js" + new URL(import.meta.url).search);

onmessage = async ({ data: { wasm, args, stdin } }) => {
  const { Wasi } = await loading;
  const wasi = new Wasi({
    args, stdin,
    stdout: (text) => postMessage({ fd: 1, text }),
    stderr: (text) => postMessage({ fd: 2, text }),
  });
  try {
    const { instance } = await WebAssembly.instantiate(wasm, wasi.imports);
    postMessage({ exit: wasi.start(instance) });
  } catch (e) {
    postMessage({ trap: String(e) });
  }
};
