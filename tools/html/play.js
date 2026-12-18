// The Try button of a listing: an editor of its program, run in a worker. The program of the listing as the
// book shows it is compiled with the site (play/<key>.wasm, or play/<key>.txt for its diagnostics); an edited
// one is sent to the compile service the page names in <meta name="ymir-play">.
const { Editor, Run, ansi, compile } = await import("./play-core.js" + new URL(import.meta.url).search);

const service = document.querySelector('meta[name="ymir-play"]')?.content || "";

async function precompiled(key, kind) {
  const r = await fetch(`play/${key}.${kind === "error" ? "txt" : "wasm"}`);
  if (!r.ok) throw new Error(`play/${key} is missing from the site`);
  return kind === "error" ? { error: await r.text() } : { wasm: await r.arrayBuffer() };
}

function panel(block) {
  const original = block.dataset.source, key = block.dataset.play, kind = block.dataset.kind;
  const root = document.createElement("div");
  root.className = "play";
  root.innerHTML = `
    <div></div>
    <div class="play-bar">
      <button type="button" class="play-run" title="Ctrl+Enter">Run</button>
      <button type="button" class="play-stop" hidden>Stop</button>
      <button type="button" class="play-reset">Reset</button>
      <span class="play-status"></span>
    </div>
    <details class="play-stdin"><summary>Input</summary>
      <textarea spellcheck="false" aria-label="Standard input" placeholder="What the program reads"></textarea>
    </details>
    <pre class="play-out" hidden></pre>`;
  const editor = new Editor(root.firstElementChild, { keywords: "play/syntax.json", run: start });
  const stdin = root.querySelector(".play-stdin textarea");
  const run = root.querySelector(".play-run"), stop = root.querySelector(".play-stop");
  const status = root.querySelector(".play-status"), out = root.querySelector(".play-out");
  let running = null;
  editor.value = original;

  function finish(text, failed) {
    running = null;
    run.hidden = false;
    stop.hidden = true;
    status.textContent = text;
    status.classList.toggle("failed", !!failed);
  }

  async function start() {
    running?.stop();
    out.hidden = false;
    out.innerHTML = "";
    status.classList.remove("failed");
    status.textContent = "compiling…";
    run.disabled = true;
    const source = editor.value;
    let result;
    try {
      result = source === original ? await precompiled(key, kind) : await compile(service, source);
    } catch (e) {
      result = { notice: String(e.message || e) };
    } finally {
      run.disabled = false;
    }
    if (result.notice) { out.hidden = true; return finish(result.notice, true); }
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
      },
      done: finish,
    });
  }

  run.addEventListener("click", start);
  stop.addEventListener("click", () => running?.stop());
  root.querySelector(".play-reset").addEventListener("click", () => { editor.value = original; });
  root.close = () => running?.stop();
  root.start = start;
  root.editor = editor;
  return root;
}

for (const block of document.querySelectorAll(".code[data-play]")) {
  const button = Object.assign(document.createElement("button"), {
    type: "button", className: "try", textContent: "Try", title: "Edit and run this program",
  });
  let open = null;
  button.addEventListener("click", () => {
    if (!open) {
      open = panel(block);
      block.after(open);
      open.start();
      open.editor.focus();
    } else {
      open.hidden = !open.hidden;
      if (open.hidden) open.close();
    }
    button.textContent = open.hidden ? "Try" : "Close";
  });
  block.append(button);
}
