let token = "";
let state = {};
const $ = (selector) => document.querySelector(selector);
const el = (tag, value, className) => {
  const n = document.createElement(tag);
  if (value !== undefined) n.textContent = value;
  if (className) n.className = className;
  return n;
};
function notice(message, error = false) {
  $("#notice").textContent = message;
  $("#notice").className = error ? "error" : "";
}
function button(label, action, className = "secondary") {
  const b = el("button", label, className);
  b.type = "button";
  b.onclick = async () => {
    b.disabled = true;
    try {
      await action();
    } catch (e) {
      notice(e.message, true);
    } finally {
      b.disabled = false;
    }
  };
  return b;
}
function item(title, detail, tag = "") {
  const n = el("article", undefined, "item");
  n.append(el("h3", title));
  if (tag) n.append(el("span", tag, "tag"));
  n.append(el("p", detail));
  return n;
}
function empty(target, message) {
  target.replaceChildren(el("p", message, "empty"));
}
function stats(values) {
  const target = $("#stats");
  target.replaceChildren();
  for (const [label, value] of values) {
    const n = el("div", undefined, "stat");
    n.append(el("strong", String(value)), el("span", label));
    target.append(n);
  }
}
function download(name, value) {
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(value, null, 2)], { type: "application/json" }),
  );
  const a = el("a");
  a.href = url;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
async function api(payload) {
  const response = await fetch("/api/action", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-App-Token": token },
    body: JSON.stringify(payload),
  });
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || "Request failed");
  state = body.data;
  render();
  return body.result;
}
function form(selector, action) {
  $(selector).onsubmit = async (event) => {
    event.preventDefault();
    const f = event.currentTarget;
    const submit = f.querySelector("[type=submit]");
    submit.disabled = true;
    try {
      await action(Object.fromEntries(new FormData(f)));
      notice("Done.");
    } catch (e) {
      notice(e.message, true);
    } finally {
      submit.disabled = false;
    }
  };
}
async function start() {
  try {
    const response = await fetch("/api/state");
    if (!response.ok) throw new Error("Could not load local data.");
    const body = await response.json();
    token = body.token;
    state = body.data;
    render();
  } catch (e) {
    notice(e.message, true);
  }
}

function render() {
  stats([
    ["Documents", state.documents.length],
    [
      "Stored characters",
      state.documents.reduce((a, b) => a + b.characters, 0),
    ],
  ]);
  const list = $("#list");
  list.replaceChildren();
  if (!state.documents.length)
    empty(list, "Your shelf is empty. Import or paste your first note.");
  for (const d of state.documents) {
    const n = item(d.title, d.characters + " characters");
    n.append(
      button("Read", () => read(d.id)),
      button(
        "Delete",
        async () => {
          if (
            confirm(
              "Delete this saved document? The original file stays unchanged.",
            )
          ) {
            await api({ action: "delete", id: d.id });
            $("#results").replaceChildren();
            $("#reader").hidden = true;
          }
        },
        "danger",
      ),
    );
    list.append(n);
  }
}
async function read(id) {
  const d = await api({ action: "read", id });
  $("#read-title").textContent = d.title;
  $("#read-content").textContent = d.content;
  $("#reader").hidden = false;
}
form("#document-form", async (data) => {
  await api({ ...data, action: "add" });
  $("#document-form").reset();
});
form("#search-form", async (data) => {
  const result = await api({ ...data, action: "search" });
  const target = $("#results");
  target.replaceChildren();
  if (!result.matches.length)
    empty(target, "No matching words found. Try a different term.");
  for (const d of result.matches) {
    const n = item(d.title, d.excerpt);
    n.append(button("Read document", () => read(d.id)));
    target.append(n);
  }
});
$("#file").onchange = async (event) => {
  try {
    const f = event.target.files[0];
    if (!f) return;
    if (f.size > 800000 || !/\.(txt|md)$/i.test(f.name))
      throw new Error("Choose a UTF-8 .txt or .md file under 800 KB.");
    const content = new TextDecoder("utf-8", { fatal: true }).decode(
      await f.arrayBuffer(),
    );
    if (content.length > 200000)
      throw new Error("Document exceeds 200,000 characters.");
    $("#title").value = f.name;
    $("#content").value = content;
    notice("Imported. Choose Save document to store it.");
  } catch (e) {
    notice(e.message, true);
  }
};
start();
