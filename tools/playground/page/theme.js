// The theme kept in the browser, or the one of the system, set before the page is drawn.
if (localStorage.getItem("ymir-theme") === "dark" ||
    (!localStorage.getItem("ymir-theme") && matchMedia("(prefers-color-scheme: dark)").matches))
  document.documentElement.classList.add("dark");
