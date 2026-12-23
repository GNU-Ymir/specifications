// The Run and Open buttons of a listing. Run executes its program, compiled with the site (play/<key>.wasm, or
// play/<key>.txt for the diagnostics of an error demo), in a panel under it; Open opens it in the playground.
// The questions of the exercises only have Open.
const { Run, ansi } = await import("./play-core.js" + new URL(import.meta.url).search);

const icon = (path) => `<svg viewBox="0 0 24 24" aria-hidden="true">${path}</svg>`;
const PLAY = icon('<path class="fill" d="M8 5.5v13l10.5-6.5z"/>');
const STOP = icon('<rect class="fill" x="6.5" y="6.5" width="11" height="11" rx="1.5"/>');
const OPEN = icon('<path d="M14 4h6v6M20 4l-8.5 8.5M18 13.5V19a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5.5"/>');

async function precompiled(key, kind) {
  const r = await fetch(`play/${key}.${kind === "error" ? "txt" : "wasm"}`);
  if (!r.ok) throw new Error(`play/${key} is missing from the site`);
  return kind === "error" ? { error: await r.text() } : { wasm: await r.arrayBuffer() };
}

function panel() {
  const root = document.createElement("div");
  root.className = "play";
  root.innerHTML = `
    <div class="play-bar">
      <span class="play-status"></span>
      <button type="button" class="play-close" title="Close" aria-label="Close">×</button>
    </div>
    <pre class="play-out"></pre>
    <details class="play-stdin"><summary>Input</summary>
      <textarea spellcheck="false" aria-label="Standard input"
                placeholder="What the program reads, the next time it runs"></textarea>
    </details>`;
  return root;
}

for (const block of document.querySelectorAll(".code[data-open]")) {
  const { play: key, kind, open: link } = block.dataset;
  const run = Object.assign(document.createElement("button"), { type: "button", className: "run", innerHTML: PLAY });
  const open = Object.assign(document.createElement("a"), {
    className: "open", href: link, target: "_blank", rel: "noopener", innerHTML: OPEN,
    title: "Open in the playground",
  });
  open.setAttribute("aria-label", "Open in the playground");
  const label = (text) => { run.title = text; run.setAttribute("aria-label", text); };
  label("Run the program");
  block.querySelector(".tools").append(...(key ? [run, open] : [open]));

  let view = null, running = null;
  const finish = (text, failed) => {
    running = null;
    run.innerHTML = PLAY;
    label("Run the program");
    const status = view.querySelector(".play-status");
    status.textContent = text;
    status.classList.toggle("failed", !!failed);
  };

  run.addEventListener("click", async () => {
    if (running) return running.stop();
    if (!view) {
      view = panel();
      block.after(view);
      view.querySelector(".play-close").addEventListener("click", () => {
        running?.stop();
        view.hidden = true;
      });
    }
    view.hidden = false;
    const out = view.querySelector(".play-out"), status = view.querySelector(".play-status");
    out.innerHTML = "";
    status.classList.remove("failed");
    status.textContent = "loading…";
    let result;
    try {
      result = await precompiled(key, kind);
    } catch (e) {
      return finish(String(e.message || e), true);
    }
    if (result.error) {
      out.innerHTML = ansi(result.error);
      return finish("does not compile", true);
    }
    status.textContent = "running…";
    run.innerHTML = STOP;
    label("Stop the program");
    running = new Run(result.wasm, {
      stdin: view.querySelector(".play-stdin textarea").value,
      write: (fd, text) => {
        const span = document.createElement("span");
        if (fd === 2) span.className = "stderr";
        span.textContent = text;
        out.append(span);
      },
      done: finish,
    });
  });
}
