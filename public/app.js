// Services and barbers match the demo bot @sharpcut_demo_bot and api/lead.py.
const SERVICES = [
  { id: 1, en: "Men’s haircut", uk: "Чоловіча стрижка", price: 25,
    about: { en: "Wash, cut and styling", uk: "Миття, стрижка й укладка" } },
  { id: 2, en: "Beard trim", uk: "Стрижка бороди", price: 15,
    about: { en: "Shape, trim and clean edges", uk: "Форма, довжина й чіткі контури" } },
  { id: 3, en: "Haircut + beard", uk: "Стрижка + борода", price: 35,
    about: { en: "Both in one visit", uk: "Усе за один візит" } },
  { id: 4, en: "Kids haircut", uk: "Дитяча стрижка", price: 20,
    about: { en: "A calm cut for a younger client", uk: "Спокійна стрижка для малих клієнтів" } },
];
const BARBERS = [
  { id: 0, en: "Any barber", uk: "Будь-який майстер" },
  { id: 1, en: "Alex", uk: "Олександр" },
  { id: 2, en: "Max", uk: "Максим" },
  { id: 3, en: "Daniel", uk: "Данило" },
];
const OPEN = 10, CLOSE = 20, DAYS_AHEAD = 7;

// English texts live in index.html; only messages that are not on the page are here.
const EN = {
  title: document.title,
  eName: "Enter your name.",
  ePhone: "Enter a phone number with the code, like +1 202 555 0143.",
  sending: "Sending…",
  ok: "Request sent. We’ll call you to confirm the time.",
  demo: "The form works. This is a demo, so no message was sent.",
  fail: "The request didn’t go through. Try again, or book in Telegram.",
  limit: "Too many requests in a row. Try again in a minute.",
  today: "Today", tomorrow: "Tomorrow", phName: "Name", phPhone: "phone", msg: "New booking request",
};
document.querySelectorAll("[data-t]").forEach((el) => { EN[el.dataset.t] = el.textContent; });

const UK = {
  title: "Барбершоп Sharp Cut: стрижки та борода, запис онлайн",
  skip: "До форми запису", navPrices: "Ціни", navTeam: "Майстри", navFaq: "Запитання", navVisit: "Контакти",
  h1: "Гарна стрижка точно вчасно.",
  lead: "Три майстри й одна неквапна година лише для вас. Оберіть час, а ми зателефонуємо, щоб його підтвердити.",
  cta: "Записатися", ctaBot: "Або запишіться через нашого Telegram-бота", qGo: "Обрати час",
  pricesH: "Послуги", pricesP: "Кожен візит триває годину. Оберіть послугу, щоб записатися.",
  teamH: "Оберіть, у чиє крісло сісти", b1: "Олександр", b2: "Максим", b3: "Данило", pick: "Записатися до майстра",
  a1: "Класичні стрижки й робота ножицями", a2: "Борода й короткі фейди", a3: "Довше волосся й кучері",
  bookH: "Забронюйте свою годину", fService: "Послуга", fBarber: "Майстер", fDay: "День", fTime: "Час",
  fName: "Ваше ім’я", fPhone: "Телефон", send: "Надіслати заявку",
  tgH: "Що отримує власник у Telegram",
  tgP: "Заповніть форму й подивіться, як змінюється повідомлення. Воно приходить одразу, щойно клієнт надішле заявку.",
  faqH: "Перш ніж прийти",
  q1: "Чи заброньовано час одразу після відправлення форми?",
  r1: "Ще ні. Спершу ми вам зателефонуємо. Час ваш, щойно ми про нього домовимося.",
  q2: "Не знаю, яку стрижку хочу",
  r2: "Приходьте як є. Майстер подивиться на волосся, запитає, скільки часу ви готові приділяти укладці, і порадить, що вам пасуватиме.",
  q3: "Чи можна обрати майстра?",
  r3: "Так. Оберіть його у формі або залиште «Будь-який майстер», щоб мати більше вільного часу на вибір.",
  q4: "Чи стрижете дітей?",
  r4: "Так, це окрема послуга за $20. На неї теж є ціла година, тож поспішати не доведеться.",
  visitH: "Відчинено щодня, 10:00–20:00", vAddrV: "вул. Прикладна, 12, центр міста",
  foot: "Демонстраційний проєкт. Sharp Cut не є справжнім барбершопом.",
  eName: "Вкажіть ім’я.",
  ePhone: "Вкажіть номер із кодом, наприклад +380 67 123 45 67.",
  sending: "Надсилаємо…",
  ok: "Заявку надіслано. Ми зателефонуємо, щоб підтвердити час.",
  demo: "Форма працює. Це демо, тому повідомлення нікому не надіслано.",
  fail: "Не вдалося надіслати заявку. Спробуйте ще раз або запишіться через Telegram.",
  limit: "Забагато заявок поспіль. Спробуйте за хвилину.",
  today: "Сьогодні", tomorrow: "Завтра", phName: "Ім’я", phPhone: "телефон", msg: "Нова заявка на запис",
};

const $ = (id) => document.getElementById(id);
const form = $("form");

let lang = new URLSearchParams(location.search).get("lang");
try { lang = lang || localStorage.getItem("lang"); } catch { /* storage is blocked */ }
if (lang !== "uk") lang = "en";
const t = (key) => (lang === "uk" ? UK : EN)[key];

// --- Days and times ---
const pad = (n) => String(n).padStart(2, "0");
const iso = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;

function slots(date) {
  const now = new Date();
  const first = iso(now) === date ? Math.max(OPEN, now.getHours() + 1) : OPEN;
  return Array.from({ length: Math.max(0, CLOSE - first) }, (_, i) => `${pad(first + i)}:00`);
}

function dayLabel(d, offset) {
  if (offset === 0) return t("today");
  if (offset === 1) return t("tomorrow");
  return d.toLocaleDateString(lang === "uk" ? "uk-UA" : "en-GB", { weekday: "short", day: "numeric", month: "short" });
}

function days() {
  const out = [];
  for (let i = 0; out.length < DAYS_AHEAD; i++) {
    const d = new Date();
    d.setHours(12, 0, 0, 0);
    d.setDate(d.getDate() + i);
    if (slots(iso(d)).length) out.push({ value: iso(d), label: dayLabel(d, i) });
  }
  return out;
}

// --- Drawing ---
const checkedInput = (name) => form.querySelector(`[name=${name}]:checked`);
const checked = (name) => checkedInput(name)?.value;

function chips(box, name, items, selected) {
  const pick = items.some((i) => i.value === selected) ? selected : items[0]?.value;
  box.replaceChildren(...items.map((i) => {
    const label = document.createElement("label");
    const input = document.createElement("input");
    const span = document.createElement("span");
    Object.assign(input, { type: "radio", name, value: i.value, checked: i.value === pick });
    span.textContent = i.label;
    label.append(input, span);
    return label;
  }));
}

function drawTimes(selected) {
  chips($("times"), "time", slots(checked("date")).map((v) => ({ value: v, label: v })), selected);
}

function options(select, items, label) {
  const old = select.value;
  select.replaceChildren(...items.map((i) => new Option(label(i), i.id)));
  if (old) select.value = old;
}

function drawMenu() {
  $("menu").replaceChildren(...SERVICES.map((s) => {
    const li = document.createElement("li");
    const btn = document.createElement("button");
    btn.type = "button";
    for (const [cls, text] of [["what", s[lang]], ["cost", `$${s.price}`], ["about", s.about[lang]]]) {
      const span = document.createElement("span");
      span.className = cls;
      span.textContent = text;
      btn.append(span);
    }
    btn.onclick = () => { $("service").value = s.id; goBook(); };
    li.append(btn);
    return li;
  }));
}

function preview() {
  const s = SERVICES.find((x) => x.id === +$("service").value);
  const b = BARBERS.find((x) => x.id === +$("barber").value);
  const [y, m, d] = checked("date").split("-");
  $("bubble").textContent =
    `✂️ ${t("msg")}\n\n${s[lang]}, $${s.price}\n💈 ${b[lang]}\n📅 ${d}.${m}.${y}, ${checked("time")}\n`
    + `👤 ${$("name").value.trim() || t("phName")}, ${$("phone").value.trim() || t("phPhone")}`;
}

function goBook() {
  preview();
  $("book").scrollIntoView();
  $("name").focus({ preventScroll: true });
}

function showError(id, text) {
  $(`e-${id}`).textContent = text;
  if (text) $(id).setAttribute("aria-invalid", "true");
  else $(id).removeAttribute("aria-invalid");
}

function setStatus(text, kind = "") {
  $("status").textContent = text;
  $("status").className = `status ${kind}`;
}

function render() {
  const date = checked("date"), time = checked("time");
  document.documentElement.lang = lang;
  document.title = t("title");
  document.querySelectorAll("[data-t]").forEach((el) => { el.textContent = t(el.dataset.t); });
  document.querySelectorAll("[data-lang]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.lang === lang));
  drawMenu();
  options($("service"), SERVICES, (s) => `${s[lang]}, $${s.price}`);
  options($("barber"), BARBERS, (b) => b[lang]);
  options($("q-service"), SERVICES, (s) => `${s[lang]}, $${s.price}`);
  options($("q-barber"), BARBERS, (b) => b[lang]);
  chips($("days"), "date", days(), date);
  drawTimes(time);
  showError("name", "");
  showError("phone", "");
  setStatus("");
  preview();
}

// --- Events ---
document.querySelectorAll("[data-lang]").forEach((b) => {
  b.onclick = () => {
    lang = b.dataset.lang;
    try { localStorage.setItem("lang", lang); } catch { /* storage is blocked */ }
    render();
  };
});

document.querySelectorAll("[data-barber]").forEach((b) => {
  b.onclick = () => { $("barber").value = b.dataset.barber; goBook(); };
});

$("q-go").onclick = () => {
  $("service").value = $("q-service").value;
  $("barber").value = $("q-barber").value;
  preview();
  $("book").scrollIntoView();
  checkedInput("date").focus({ preventScroll: true });
};

form.addEventListener("input", (e) => {
  if (e.target.name === "date") drawTimes(checked("time"));
  if (["name", "phone"].includes(e.target.id)) showError(e.target.id, "");
  setStatus("");
  preview();
});

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const data = Object.fromEntries(new FormData(form));
  const digits = data.phone.replace(/\D/g, "").length;
  const bad = [];
  if (!data.name.trim()) { showError("name", t("eName")); bad.push("name"); }
  if (digits < 9 || digits > 15) { showError("phone", t("ePhone")); bad.push("phone"); }
  if (bad.length) { $(bad[0]).focus(); return; }

  $("send").disabled = true;
  setStatus(t("sending"));
  try {
    const res = await fetch("/api/lead", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...data, lang }),
    });
    const out = await res.json().catch(() => ({}));
    if (res.ok && out.ok) {
      $("name").value = "";
      $("phone").value = "";
      preview();
      setStatus(t(out.demo ? "demo" : "ok"), "ok");
    } else {
      setStatus(t(res.status === 429 ? "limit" : "fail"), "bad");
    }
  } catch {
    setStatus(t("fail"), "bad");
  }
  $("send").disabled = false;
});

render();

// The floating button shows only while neither the main button nor the form is on screen.
const onScreen = new Set();
const watcher = new IntersectionObserver((entries) => {
  for (const e of entries) e.isIntersecting ? onScreen.add(e.target) : onScreen.delete(e.target);
  document.querySelector(".sticky").classList.toggle("hide", onScreen.size > 0);
});
watcher.observe(document.querySelector(".quick"));
watcher.observe(document.querySelector(".visit .btn"));
watcher.observe($("book"));
