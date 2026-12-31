// The More styles window: install, update and remove a style. It posts on its own,
// not with the form, and puts up what the frame answers.
import {notHere, signedOut, wireClosing} from "./common.js";
import {wireHints} from "./page.js";

const dialog = document.getElementById("styles");
const packs = dialog.querySelector(".packs");
const choices = document.getElementById("style-choices");
wireClosing(dialog);

const tell = (text) => {
  const line = Object.assign(document.createElement("p"), {className: "pack bad", textContent: text});
  line.setAttribute("role", "alert");
  packs.replaceChildren(line);
};

// New rows, with the focus and an open hint left where they were: during an install they
// come every second. A focused button that is gone passes the focus to its style's name.
function putUp(rows) {
  const parts = () => [...packs.children].map((pack) => [...pack.querySelectorAll("a, .hint, button")]);
  const place = (wanted) => {
    const pack = parts().findIndex((all) => all.some(wanted));
    return pack < 0 ? null : [pack, parts()[pack].findIndex(wanted)];
  };
  const focused = place((part) => part === document.activeElement);
  const open = place((part) => part.classList.contains("open"));
  packs.innerHTML = rows;
  wireHints(packs);
  const now = parts();
  if (focused) (now[focused[0]]?.[focused[1]] ?? now[focused[0]]?.[0])?.focus();
  if (open) now[open[0]]?.[open[1]]?.click();
}

// The Artwork card's radios, which an install or a removal changes.
function choose(html) {
  const next = document.createElement("div");
  next.innerHTML = html;
  if (next.innerHTML === choices.innerHTML) return;  // or it would take the focus with it
  const radios = () => [...choices.querySelectorAll("input")];
  const picked = radios().find((radio) => radio.checked)?.value;
  choices.innerHTML = html;
  const same = radios().find((radio) => radio.value === picked);
  if (same) same.checked = true;
  else location.reload();  // the style in use is gone, and the page with it
}

let following = false;
async function ask(query, body) {
  let working = following;
  try {
    const answer = await fetch("styles" + query, {cache: "no-store", ...(body && {method: "POST", body})});
    if (signedOut(answer)) return;
    if (answer.status === 403) {
      tell(notHere);
      return;
    }
    const state = await answer.json();
    working = state.working;
    putUp(state.rows);
    choose(state.choices);
  } catch (e) {
    if (!working) tell("The frame did not answer.");
  }
  // An install goes on with the window closed, so the card still learns how it ended.
  if (working && !following) follow();
  following = working;
}
function follow() {
  setTimeout(async () => {
    await ask("");
    if (following) follow();
  }, 1000);
}

function open() {
  packs.innerHTML = '<p class="pack"><span class="spinner inline"></span></p>';
  dialog.showModal();
}
const install = (style) => ask("", new URLSearchParams({action: "install", style}));

// Not there while there is no style to install.
document.getElementById("more-styles")?.addEventListener("click", () => {
  open();
  ask("?fresh");
});
choices.addEventListener("click", (e) => {
  const style = e.target.dataset.install;
  if (!style) return;
  open();
  install(style);
});
packs.addEventListener("click", (e) => {
  const {install: wanted, remove, name} = e.target.dataset;
  if (wanted) install(wanted);
  if (remove && confirm(`Are you sure you want to remove ${name}?`)) {
    ask("", new URLSearchParams({action: "remove", style: remove}));
  }
});
