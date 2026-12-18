// The playground: a program edited, compiled by the service of this site and run in a worker. It is kept in the
// browser, and Share puts it, compressed, in the fragment of a link, which loading the page reads back.
const version = new URL(import.meta.url).search;
const { Editor, Run, ansi, compile } = await import("./play-core.js" + version);

const KEPT = "ymir-play-source";
const $ = (id) => document.getElementById(id);
const run = $("run"), stop = $("stop"), status = $("status"), out = $("out"), stdin = $("stdin");
const editor = new Editor($("editor"), { keywords: "syntax.json" + version, run: start, grow: false, numbered: true });
const examples = await fetch("examples.json" + version).then((r) => r.json());
let running = null;

for (const [i, e] of examples.entries())
  $("examples").append(Object.assign(document.createElement("option"), { value: i, textContent: e.title }));

const base64url = (bytes) => btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const unbase64url = (s) => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0));

async function pipe(bytes, stream) {
  return new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(stream)).arrayBuffer());
}

async function encode(source) {
  return base64url(await pipe(new TextEncoder().encode(source), new CompressionStream("deflate-raw")));
}

async function decode(code) {
  return new TextDecoder().decode(await pipe(unbase64url(code), new DecompressionStream("deflate-raw")));
}

// The program of the link, kept and taken out of the address so that a reload keeps its edits, or the one kept
async function initial() {
  const code = new URLSearchParams(location.hash.slice(1)).get("code");
  if (code) {
    history.replaceState(null, "", location.pathname);
    try {
      const source = await decode(code);
      localStorage.setItem(KEPT, source);
      return source;
    } catch {
      status.textContent = "the link holds no program";
    }
  }
  return localStorage.getItem(KEPT) ?? examples[0].source;
}

function finish(text, failed) {
  running = null;
  run.hidden = false;
  stop.hidden = true;
  status.textContent = text;
  status.classList.toggle("failed", !!failed);
}

async function start() {
  running?.stop();
  out.innerHTML = "";
  status.classList.remove("failed");
  status.textContent = "compiling…";
  run.disabled = true;
  const result = await compile("compile", editor.value).finally(() => { run.disabled = false; });
  if (result.notice) return finish(result.notice, true);
  if (result.error) {
    out.innerHTML = ansi(result.error);
    return finish("does not compile", true);
  }
  status.textContent = "running…";
  run.hidden = true;
  stop.hidden = false;
  running = new Run(result.wasm, {
    stdin: stdin.value,
    write: (fd, text) => {
      const span = document.createElement("span");
      if (fd === 2) span.className = "stderr";
      span.textContent = text;
      out.append(span);
      out.scrollTop = out.scrollHeight;
    },
    done: finish,
  });
}

editor.value = await initial();
let saving = null;
editor.text.addEventListener("input", () => {
  clearTimeout(saving);
  saving = setTimeout(() => localStorage.setItem(KEPT, editor.value), 300);
});

run.addEventListener("click", start);
stop.addEventListener("click", () => running?.stop());
$("examples").addEventListener("change", (e) => {
  if (e.target.value === "") return;
  editor.value = examples[e.target.value].source;
  localStorage.setItem(KEPT, editor.value);
  history.replaceState(null, "", location.pathname);
  e.target.value = "";
  editor.focus();
});
$("share").addEventListener("click", async () => {
  const link = `${location.origin}${location.pathname}#code=${await encode(editor.value)}`;
  history.replaceState(null, "", link);
  try {
    await navigator.clipboard.writeText(link);
    status.textContent = "link copied";
  } catch {
    status.textContent = "link in the address bar";
  }
  status.classList.remove("failed");
});
$("theme").addEventListener("click", () => {
  const dark = document.documentElement.classList.toggle("dark");
  localStorage.setItem("ymir-theme", dark ? "dark" : "light");
});
fetch("version").then((r) => r.ok ? r.text() : "").then((v) => { $("version").textContent = v.trim(); }).catch(() => {});
editor.focus();
