// Sidebar, dark mode and search of the HTML book.
(function () {
  const page = location.pathname.split("/").pop() || "index.html";
  const sidebar = document.getElementById("sidebar");

  for (const a of sidebar.querySelectorAll("a")) {
    const [file] = a.getAttribute("href").split("#");
    if (file !== page) continue;
    for (let li = a.closest("li"); li; li = li.parentElement.closest("li"))
      li.classList.add("open");
    if (!a.getAttribute("href").includes("#") || !sidebar.querySelector("a.current")) {
      sidebar.querySelectorAll("a.current").forEach((c) => c.classList.remove("current"));
      a.classList.add("current");
    }
  }
  const current = sidebar.querySelector("a.current");
  if (current)
    sidebar.scrollTop += current.getBoundingClientRect().top - sidebar.getBoundingClientRect().top
      - sidebar.clientHeight / 2;

  function reveal() {
    const target = location.hash ? document.getElementById(decodeURIComponent(location.hash.slice(1))) : null;
    const details = target?.closest("details");
    if (details && !details.open) {
      details.open = true;
      target.scrollIntoView();
    }
  }
  reveal();
  addEventListener("hashchange", reveal);

  async function copy(text) {
    if (navigator.clipboard && isSecureContext) return navigator.clipboard.writeText(text);
    const area = Object.assign(document.createElement("textarea"), { value: text });
    document.body.append(area);
    area.select();
    document.execCommand("copy");
    area.remove();
  }

  const icon = (path) => `<svg viewBox="0 0 24 24" aria-hidden="true">${path}</svg>`;
  const COPY = icon('<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3"/>');
  const DONE = icon('<path d="M5 12.5l4.5 4.5L19 7.5"/>');
  const FAILED = icon('<path d="M6 6l12 12M18 6L6 18"/>');

  // The buttons of a listing, at its top right: Copy, and those play.js adds after it
  for (const block of document.querySelectorAll(".code")) {
    const tools = Object.assign(document.createElement("div"), { className: "tools" });
    const button = Object.assign(document.createElement("button"), {
      type: "button", className: "copy", innerHTML: COPY, title: "Copy the code",
    });
    button.setAttribute("aria-label", "Copy the code");
    button.addEventListener("click", async () => {
      const lines = [...block.querySelectorAll(".line")].map((line) => {
        const clone = line.cloneNode(true);
        clone.querySelector(".ln")?.remove();
        return clone.textContent;
      });
      try {
        await copy(lines.join("\n") + "\n");
        button.innerHTML = DONE;
        button.title = "Copied";
      } catch {
        button.innerHTML = FAILED;
        button.title = "Could not copy";
      }
      setTimeout(() => { button.innerHTML = COPY; button.title = "Copy the code"; }, 1500);
    });
    tools.append(button);
    block.append(tools);
  }

  document.getElementById("menu-toggle").addEventListener("click", () => {
    const narrow = matchMedia("(max-width: 900px)").matches;
    document.body.classList.toggle(narrow ? "menu-open" : "menu-closed");
  });
  document.querySelector("main").addEventListener("click", () =>
    document.body.classList.remove("menu-open"));

  document.getElementById("theme-toggle").addEventListener("click", () => {
    const dark = document.documentElement.classList.toggle("dark");
    localStorage.setItem("ymir-theme", dark ? "dark" : "light");
  });

  document.addEventListener("keydown", (e) => {
    if (e.target.matches("input, textarea") || e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.key === "ArrowLeft") document.querySelector(".pager .prev")?.click();
    if (e.key === "ArrowRight") document.querySelector(".pager .next")?.click();
    if (e.key === "/" || e.key === "s") { e.preventDefault(); input.focus(); }
  });

  const input = document.getElementById("search");
  const results = document.getElementById("search-results");
  let index = null;

  const escape = (s) => s.replace(/[&<>"]/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const highlight = (s, terms) => {
    let out = escape(s);
    for (const t of terms)
      out = out.replace(new RegExp(escape(t).replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "gi"),
        (m) => `<mark>${m}</mark>`);
    return out;
  };

  async function search() {
    const q = input.value.trim().toLowerCase();
    if (!q) { results.hidden = true; return; }
    if (!index) index = await (await fetch("search.json")).json();
    const terms = q.split(/\s+/);
    const hits = [];
    for (const e of index) {
      const t = e.t.toLowerCase(), b = e.b.toLowerCase();
      if (!terms.every((w) => t.includes(w) || b.includes(w))) continue;
      const score = terms.reduce((s, w) => s + (t.includes(w) ? 10 : 0), 0);
      hits.push([score, e]);
    }
    hits.sort((a, b) => b[0] - a[0]);
    results.innerHTML = hits.slice(0, 40).map(([, e]) => {
      const at = Math.max(0, e.b.toLowerCase().indexOf(terms[0]) - 60);
      const snippet = (at ? "…" : "") + e.b.slice(at, at + 180) + "…";
      return `<a href="${e.u}"><div class="t">${highlight(e.t || e.u, terms)}</div>` +
        `<div class="s">${highlight(snippet, terms)}</div></a>`;
    }).join("") || '<div class="none">No results</div>';
    results.hidden = false;
  }

  input.addEventListener("input", search);
  input.addEventListener("keydown", (e) => {
    const links = [...results.querySelectorAll("a")];
    let i = links.findIndex((a) => a.classList.contains("active"));
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      links[i]?.classList.remove("active");
      i = (i + (e.key === "ArrowDown" ? 1 : -1) + links.length) % links.length;
      links[i]?.classList.add("active");
      links[i]?.scrollIntoView({ block: "nearest" });
    } else if (e.key === "Enter") {
      (links[i] || links[0])?.click();
    } else if (e.key === "Escape") {
      results.hidden = true;
      input.blur();
    }
  });
  document.addEventListener("click", (e) => {
    if (!e.target.closest(".search")) results.hidden = true;
  });
})();
