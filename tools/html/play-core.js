// What edits and runs a Ymir program in a page, for the Run buttons of the book and the playground: an editor
// highlighting its source, the compilation by the compile service, and the run of the program in a worker.

const version = new URL(import.meta.url).search;

export const escape = (s) => s.replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" })[c]);

const tables = new Map();

// The classes of the keywords at url, as the exporter highlights the listings
export function keywords(url) {
  if (!tables.has(url)) tables.set(url, fetch(url).then((r) => r.json()).catch(() => ({})));
  return tables.get(url);
}

// The HTML of a Ymir source, highlighted as export_html.py highlights a listing
export function highlight(text, table) {
  let out = "", i = 0;
  const n = text.length, word = /[A-Za-z0-9_]/;
  const span = (cls, s) => `<span class="${cls}">${escape(s)}</span>`;
  while (i < n) {
    const c = text[i];
    let j;
    if (text.startsWith("//", i)) {
      j = text.indexOf("\n", i);
      j = j < 0 ? n : j;
      out += span("com", text.slice(i, j));
    } else if (text.startsWith("/*", i)) {
      j = text.indexOf("*/", i + 2);
      j = j < 0 ? n : j + 2;
      out += span("com", text.slice(i, j));
    } else if (c === '"' || c === "'") {
      j = i + 1;
      while (j < n && text[j] !== c && text[j] !== "\n") j += text[j] === "\\" ? 2 : 1;
      j = Math.min(j + 1, n);
      out += span("str", text.slice(i, j));
    } else if (/[A-Za-z_]/.test(c)) {
      j = i;
      while (j < n && word.test(text[j])) j++;
      const w = text.slice(i, j), cls = table[w];
      out += cls ? span(cls, w) : escape(w);
    } else {
      j = i + 1;
      out += escape(c);
    }
    i = j;
  }
  return out;
}

// The text of brokkr's diagnostics, its SGR sequences as spans
export function ansi(text) {
  let out = "", open = false, cls = [];
  for (const part of text.split(/(\x1b\[[0-9;]*m)/)) {
    const m = part.match(/^\x1b\[([0-9;]*)m$/);
    if (!m) { out += escape(part); continue; }
    for (const code of (m[1] || "0").split(";").map(Number)) {
      if (code === 0) cls = [];
      else if (code === 1) cls.push("a-b");
      else if (code === 4) cls.push("a-u");
      else if ((code >= 30 && code <= 37) || (code >= 90 && code <= 97)) cls.push(`a-${code % 60}`);
    }
    if (open) out += "</span>";
    open = cls.length > 0;
    if (open) out += `<span class="${[...new Set(cls)].join(" ")}">`;
  }
  return open ? out + "</span>" : out;
}

const compiled = new Map();

// Compiles source with the service at url: { wasm }, { error } (the diagnostics), or { notice } when it did not
export async function compile(url, source) {
  if (compiled.has(source)) return compiled.get(source);
  if (!url) return { notice: "There is no compile service." };
  let r;
  try {
    r = await fetch(url, { method: "POST", body: source, headers: { "Content-Type": "text/plain; charset=utf-8" } });
  } catch {
    return { notice: "The compile service cannot be reached." };
  }
  let result;
  if (r.ok) result = { wasm: await r.arrayBuffer() };
  else if (r.status === 422) result = { error: await r.text() };
  else if (r.status === 429 || r.status === 503) {
    const after = r.headers.get("Retry-After");
    return { notice: (await r.text()).trim() + (after ? ` (${after} s)` : "") };
  } else return { notice: `The compile service answered ${r.status}: ${(await r.text()).trim()}` };
  compiled.set(source, result);
  return result;
}

// A textarea over its highlighted copy, in root. With grow, it is as high as its lines; else it scrolls. With
// numbered, the numbers of its lines are on its left
export class Editor {
  constructor(root, { keywords: url, run = () => {}, grow = true, numbered = false } = {}) {
    root.classList.add("play-code");
    root.classList.toggle("numbered", numbered);
    root.innerHTML = `${numbered ? '<pre class="play-lines" aria-hidden="true"></pre>' : ""}
      <pre class="play-hl" aria-hidden="true"></pre>
      <textarea class="play-editor" spellcheck="false" autocapitalize="off" autocomplete="off"
                aria-label="Program"></textarea>`;
    this.gutter = root.querySelector(".play-lines");
    this.hl = root.querySelector(".play-hl");
    this.text = root.querySelector("textarea");
    this.grow = grow;
    this.table = {};
    keywords(url).then((t) => { this.table = t; this.refresh(); });
    this.text.addEventListener("input", () => this.refresh());
    this.text.addEventListener("scroll", () => this.sync());
    this.text.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); run(); }
      if (e.key === "Tab" && !e.shiftKey) {
        e.preventDefault();
        this.text.setRangeText("    ", this.text.selectionStart, this.text.selectionEnd, "end");
        this.refresh();
      }
    });
  }

  get value() { return this.text.value; }
  set value(v) { this.text.value = v; this.refresh(); }
  focus() { this.text.focus(); }

  refresh() {
    if (this.grow) this.text.rows = Math.max(4, this.text.value.split("\n").length + 1);
    this.hl.innerHTML = highlight(this.text.value, this.table) + "\n";
    const count = this.text.value.split("\n").length;
    if (this.gutter && this.gutter.childElementCount !== count)
      this.gutter.innerHTML = Array.from({ length: count }, (_, i) => `<span>${i + 1}</span>`).join("\n") + "\n";
    this.sync();
  }

  sync() {
    this.hl.scrollLeft = this.text.scrollLeft;
    this.hl.scrollTop = this.text.scrollTop;
    if (this.gutter) this.gutter.scrollTop = this.text.scrollTop;
  }
}

// A program running in a worker: write(fd, text) gets its output, done(status, failed) its end, once
export class Run {
  constructor(wasm, { stdin = "", write, done, timeLimit = 10000, outputLimit = 200000 }) {
    this.done = done;
    let written = 0;
    this.worker = new Worker(new URL("play-worker.js" + version, import.meta.url), { type: "module" });
    this.worker.onmessage = ({ data }) => {
      if (data.text !== undefined) {
        written += data.text.length;
        if (written > outputLimit) return this.stop(`stopped: more than ${outputLimit / 1000} kB of output`);
        write(data.fd, data.text);
      } else if (data.exit !== undefined) {
        this.end(`exit ${data.exit}`, data.exit !== 0);
      } else if (data.trap !== undefined) {
        this.end(/unreachable/.test(data.trap) ? "aborted" : `aborted: ${data.trap}`, true);
      }
    };
    this.worker.onerror = (e) => this.end(`the worker failed: ${e.message}`, true);
    this.worker.postMessage({ wasm: wasm.slice(0), args: ["main"], stdin });
    this.timer = setTimeout(() => this.stop(`stopped after ${timeLimit / 1000} s`), timeLimit);
  }

  stop(text = "stopped") { this.end(text, true); }

  end(text, failed) {
    if (!this.worker) return;
    clearTimeout(this.timer);
    this.worker.terminate();
    this.worker = null;
    this.done(text, failed);
  }
}
