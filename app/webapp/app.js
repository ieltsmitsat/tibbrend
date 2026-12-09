/* Kitob do'koni — Telegram Mini App. Plain JS, no build step. */
(() => {
  "use strict";

  const tg = window.Telegram && window.Telegram.WebApp;
  const inTelegram = !!(tg && tg.initData);
  const params = new URLSearchParams(location.search);
  const API = "/api/webapp";
  const CART_KEY = "kitob_cart_v1";
  const FORM_KEY = "kitob_form_v1";

  const TEXT = {
    uz: {
      search: "Kitob yoki muallif qidiring", all: "Hammasi", add: "Savatga", out: "Tugagan", left: "{n} ta qoldi",
      cart: "Savat", cartBtn: "Savat · {n} ta · {sum}", empty: "Savat bo'sh", emptyHint: "Katalogdan kitob tanlang",
      toCatalog: "Katalogga qaytish", nothing: "Hech narsa topilmadi", items: "Kitoblar", delivery: "Yetkazib berish",
      free: "bepul", total: "Jami", checkout: "Rasmiylashtirish · {sum}", freeLeft: "Yana {sum} — yetkazib berish bepul",
      freeOk: "Yetkazib berish bepul 🎉", name: "Ism", phone: "Telefon", sharePhone: "Telegramdan olish",
      how: "Qabul qilish", pickup: "Olib ketish", address: "Manzil", addressPh: "Shahar, ko'cha, uy, mo'ljal",
      pay: "To'lov", card: "Karta", cash: "Naqd", note: "Izoh (ixtiyoriy)", order: "Buyurtma berish · {sum}",
      sending: "Yuborilmoqda…", errName: "Ismingizni yozing", errPhone: "Telefon raqam noto'g'ri",
      errAddress: "Xaritada belgilang yoki manzilni yozing", thanks: "Rahmat!",
      onMap: "Manzil xaritada", mapHint: "Xaritani suring: 📍 yetkazib berish nuqtasida tursin",
      details: "Uy, xonadon, mo'ljal", detailsPh: "Masalan: 12-uy, 45-xonadon, maktab yonida",
      locating: "Joylashuv aniqlanmoqda…", locErr: "Joylashuvni aniqlab bo'lmadi. Xaritada qo'lda belgilang.",
      locDenied: "Joylashuvga ruxsat berilmagan. Telegram sozlamalarida ruxsat bering yoki xaritada belgilang.",
      myLocation: "Mening joylashuvim", orderNo: "Buyurtma #{id} qabul qilindi",
      payCard: "Shu kartaga {sum} o'tkazing", copy: "Nusxa", copied: "Nusxa olindi",
      sendReceipt: "To'lovdan so'ng chek rasmini botga yuboring — bot sizni kutyapti.",
      cashNote: "Kuryer bilan bog'lanamiz, to'lov qabul qilganda.", close: "Botga qaytish",
      myOrders: "Buyurtmalarim", noOrders: "Hali buyurtma yo'q", back: "Orqaga", about: "Kitob haqida",
      specs: "Ma'lumot", lang: "Til", pages: "Bet", cover: "Muqova", author: "Muallif", inStock: "Sotuvda bor",
      pickupAt: "Olib ketish manzili", hours: "Ish vaqti", networkErr: "Internet bilan muammo, qayta urinib ko'ring",
      openInTg: "Buyurtma berish uchun do'konni Telegram botdan oching", added: "Savatga qo'shildi", paid: "to'langan",
      freeFrom: "{sum} dan ortiq buyurtmaga yetkazib berish bepul", checkoutTitle: "Rasmiylashtirish",
      payExact: "Aynan {sum} o'tkazing", waiting: "To'lov kutilmoqda… {time}", paidOk: "To'lov qabul qilindi ✅",
      paidHint: "Buyurtma tasdiqlandi, tez orada yetkazamiz.", expired: "To'lov vaqti tugadi",
      repay: "Qayta to'lash", autoHint: "Pul tushishi bilan buyurtma o'zi tasdiqlanadi, chek kerak emas.",
      exactWarn: "Summa aynan shunday bo'lishi kerak, aks holda to'lov aniqlanmaydi.",
    },
    ru: {
      search: "Поиск книги или автора", all: "Все", add: "В корзину", out: "Нет в наличии", left: "Осталось {n} шт",
      cart: "Корзина", cartBtn: "Корзина · {n} шт · {sum}", empty: "Корзина пуста", emptyHint: "Выберите книгу в каталоге",
      toCatalog: "В каталог", nothing: "Ничего не найдено", items: "Книги", delivery: "Доставка",
      free: "бесплатно", total: "Итого", checkout: "Оформить · {sum}", freeLeft: "Ещё {sum} — доставка бесплатно",
      freeOk: "Доставка бесплатно 🎉", name: "Имя", phone: "Телефон", sharePhone: "Из Telegram",
      how: "Получение", pickup: "Самовывоз", address: "Адрес", addressPh: "Город, улица, дом, ориентир",
      pay: "Оплата", card: "Карта", cash: "Наличные", note: "Комментарий (необязательно)", order: "Заказать · {sum}",
      sending: "Отправляем…", errName: "Укажите имя", errPhone: "Неверный номер телефона",
      errAddress: "Отметьте на карте или напишите адрес", thanks: "Спасибо!",
      onMap: "Адрес на карте", mapHint: "Двигайте карту: 📍 должна стоять на месте доставки",
      details: "Дом, квартира, ориентир", detailsPh: "Например: дом 12, кв. 45, возле школы",
      locating: "Определяем местоположение…", locErr: "Не удалось определить местоположение. Отметьте на карте.",
      locDenied: "Нет доступа к геолокации. Разрешите в настройках Telegram или отметьте на карте.",
      myLocation: "Моё местоположение", orderNo: "Заказ #{id} принят",
      payCard: "Переведите {sum} на эту карту", copy: "Копировать", copied: "Скопировано",
      sendReceipt: "После оплаты отправьте фото чека боту — бот ждёт.",
      cashNote: "Курьер свяжется с вами, оплата при получении.", close: "Вернуться в бот",
      myOrders: "Мои заказы", noOrders: "Заказов пока нет", back: "Назад", about: "О книге",
      specs: "Информация", lang: "Язык", pages: "Страниц", cover: "Обложка", author: "Автор", inStock: "В наличии",
      pickupAt: "Адрес самовывоза", hours: "Время работы", networkErr: "Проблема с интернетом, попробуйте ещё раз",
      openInTg: "Чтобы оформить заказ, откройте магазин из Telegram-бота", added: "Добавлено в корзину", paid: "оплачен",
      freeFrom: "Бесплатная доставка при заказе от {sum}", checkoutTitle: "Оформление",
      payExact: "Переведите ровно {sum}", waiting: "Ожидаем оплату… {time}", paidOk: "Оплата получена ✅",
      paidHint: "Заказ подтверждён, скоро доставим.", expired: "Время оплаты истекло",
      repay: "Оплатить снова", autoHint: "Как только деньги поступят, заказ подтвердится сам, чек не нужен.",
      exactWarn: "Сумма должна быть точно такой, иначе платёж не определится.",
    },
  };

  const S = {
    lang: params.get("lang") || ((tg && tg.initDataUnsafe && tg.initDataUnsafe.user && tg.initDataUnsafe.user.language_code) === "ru" ? "ru" : "uz"),
    shop: null, categories: [], books: [], byId: new Map(),
    cat: 0, q: "",
    cart: readJSON(CART_KEY, {}), // { bookId: qty }
    form: Object.assign({ full_name: "", phone: "", delivery_type: "delivery", address: "", payment_method: "card", note: "" }, readJSON(FORM_KEY, {})),
    errors: {}, me: null, stack: [], view: "list", arg: null, sending: false, lastOrder: null,
  };

  const $app = document.getElementById("app");
  const $toast = document.getElementById("toast");
  const $fallback = document.getElementById("fallback-main");

  // --- helpers ------------------------------------------------------------------------

  function readJSON(key, def) { try { return JSON.parse(localStorage.getItem(key)) || def; } catch (_) { return def; } }
  function save() { localStorage.setItem(CART_KEY, JSON.stringify(S.cart)); }
  function saveForm() { const f = Object.assign({}, S.form); delete f.note; localStorage.setItem(FORM_KEY, JSON.stringify(f)); }
  function t(key, vars) {
    let s = (TEXT[S.lang] || TEXT.uz)[key] || TEXT.uz[key] || key;
    if (vars) for (const k in vars) s = s.replace("{" + k + "}", vars[k]);
    return s;
  }
  function esc(v) {
    return String(v == null ? "" : v).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }
  function money(n) { return String(Math.round(n || 0)).replace(/\B(?=(\d{3})+(?!\d))/g, " ") + (S.lang === "ru" ? " сум" : " so'm"); }
  function haptic(kind) {
    if (!tg || !tg.HapticFeedback) return;
    try { kind === "success" || kind === "error" ? tg.HapticFeedback.notificationOccurred(kind) : tg.HapticFeedback.impactOccurred(kind || "light"); } catch (_) { /* old client */ }
  }
  function toast(msg) {
    $toast.textContent = msg; $toast.hidden = false;
    clearTimeout(toast._t); toast._t = setTimeout(() => { $toast.hidden = true; }, 2200);
  }
  function norm(s) { return String(s || "").toLowerCase().replace(/[ʻʼ‘’`]/g, "'"); }

  async function api(path, opts) {
    const headers = Object.assign({ "Content-Type": "application/json" }, (opts && opts.headers) || {});
    if (tg && tg.initData) headers["X-Telegram-Init-Data"] = tg.initData;
    const res = await fetch(API + path, Object.assign({}, opts, { headers }));
    let body = null;
    try { body = await res.json(); } catch (_) { /* empty body */ }
    if (!res.ok) {
      let detail = body && body.detail;
      if (Array.isArray(detail)) detail = detail.map((d) => d.msg).join(", ");
      const err = new Error(detail || "HTTP " + res.status); err.status = res.status; throw err;
    }
    return body;
  }

  // Deterministic gradient cover for books without a picture.
  function coverHTML(b) {
    if (b.image_url) return `<div class="cover"><img src="${esc(b.image_url)}" alt="" loading="lazy" onerror="this.remove()">${badge(b)}</div>`;
    let h = 0; for (const ch of b.title) h = (h * 31 + ch.charCodeAt(0)) % 360;
    const bg = `linear-gradient(150deg, hsl(${h} 62% 52%), hsl(${(h + 40) % 360} 58% 34%))`;
    return `<div class="cover"><div class="gen" style="background:${bg}"><div class="t">${esc(b.title)}</div><div class="a">${esc(b.author)}</div></div>${badge(b)}</div>`;
  }
  function badge(b) {
    if (!b.in_stock) return `<span class="badge">${t("out")}</span>`;
    if (b.stock <= 3) return `<span class="badge low">${t("left", { n: b.stock })}</span>`;
    return "";
  }

  // --- cart -------------------------------------------------------------------------

  function qty(id) { return S.cart[id] || 0; }
  function setQty(id, n) {
    const b = S.byId.get(id); if (!b) return;
    n = Math.max(0, Math.min(n, b.stock));
    if (n === qty(id) && n === b.stock && n > 0) { toast(t("left", { n: b.stock })); haptic("error"); return; }
    if (n) S.cart[id] = n; else delete S.cart[id];
    save(); haptic("light");
  }
  function cartLines() {
    return Object.keys(S.cart).map((id) => ({ book: S.byId.get(+id), qty: S.cart[id] })).filter((l) => l.book);
  }
  function cartCount() { return cartLines().reduce((s, l) => s + l.qty, 0); }
  function cartSum() { return cartLines().reduce((s, l) => s + l.qty * l.book.price, 0); }
  function deliveryPrice(sum) {
    if (S.form.delivery_type !== "delivery" || !S.shop) return 0;
    if (S.shop.free_delivery_from && sum >= S.shop.free_delivery_from) return 0;
    return S.shop.delivery_price;
  }
  function pruneCart() { // drop books that left the catalog, clamp to stock
    for (const id of Object.keys(S.cart)) {
      const b = S.byId.get(+id);
      if (!b || !b.in_stock) delete S.cart[id]; else S.cart[id] = Math.min(S.cart[id], b.stock);
    }
    save();
  }

  function actionHTML(b) {
    if (!b.in_stock) return `<button class="add" disabled>${t("out")}</button>`;
    const q = qty(b.id);
    if (!q) return `<button class="add" data-act="inc" data-id="${b.id}">${t("add")}</button>`;
    return `<div class="stepper"><button data-act="dec" data-id="${b.id}">−</button><span>${q}</span>` +
      `<button data-act="inc" data-id="${b.id}" ${q >= b.stock ? "disabled" : ""}>+</button></div>`;
  }

  // --- navigation and the main button --------------------------------------------------

  function go(view, arg) { S.stack.push({ view: S.view, arg: S.arg, y: window.scrollY }); S.view = view; S.arg = arg; render(); window.scrollTo(0, 0); }
  function back() {
    const prev = S.stack.pop();
    if (!prev) { if (tg && tg.close && S.view === "done") tg.close(); return; }
    S.view = prev.view; S.arg = prev.arg; render();
    window.scrollTo(0, prev.y || 0);
  }
  function home() { S.stack = []; S.view = "list"; S.arg = null; render(); window.scrollTo(0, 0); }

  let mainHandler = null;
  function setMain(text, handler, opts) {
    opts = opts || {};
    mainHandler = handler;
    if (inTelegram && tg.MainButton) {
      const mb = tg.MainButton;
      mb.setText(text);
      opts.progress ? mb.showProgress(false) : mb.hideProgress();
      opts.disabled ? mb.disable() : mb.enable();
      mb.show();
    } else {
      $fallback.textContent = text; $fallback.disabled = !!opts.disabled; $fallback.hidden = false;
    }
  }
  function hideMain() {
    mainHandler = null;
    if (inTelegram && tg.MainButton) tg.MainButton.hide(); else $fallback.hidden = true;
  }
  function onMain() { if (mainHandler) mainHandler(); }

  function syncChrome() {
    if (inTelegram && tg.BackButton) S.stack.length ? tg.BackButton.show() : tg.BackButton.hide();
    const sum = cartSum(), n = cartCount();
    if (S.view === "list" || S.view === "book") {
      n ? setMain(t("cartBtn", { n, sum: money(sum) }), () => go("cart")) : hideMain();
    } else if (S.view === "cart") {
      n ? setMain(t("checkout", { sum: money(sum + deliveryPrice(sum)) }), () => go("checkout")) : hideMain();
    } else if (S.view === "checkout") {
      setMain(S.sending ? t("sending") : t("order", { sum: money(sum + deliveryPrice(sum)) }), submitOrder, { progress: S.sending, disabled: S.sending || !n });
    } else if (S.view === "done") {
      setMain(t("close"), () => { if (inTelegram) tg.close(); else home(); });
    } else hideMain();
    const dot = document.querySelector("[data-cart-dot]");
    if (dot) { dot.textContent = n; dot.hidden = !n; }
  }

  // --- views ----------------------------------------------------------------------------

  function backBar() { return inTelegram ? "" : `<button class="link-btn" data-act="back" style="margin-bottom:8px">← ${t("back")}</button>`; }

  function filteredBooks() {
    const words = norm(S.q).split(/\s+/).filter(Boolean);
    return S.books.filter((b) => {
      if (S.cat && b.category_id !== S.cat) return false;
      if (!words.length) return true;
      const hay = norm([b.title, b.author, b.keywords, b.description].join(" "));
      return words.every((w) => hay.includes(w));
    }).sort((a, b) => (b.in_stock - a.in_stock));
  }

  function gridHTML() {
    const list = filteredBooks();
    if (!list.length) return `<div class="empty"><div class="big">🔍</div>${t("nothing")}</div>`;
    return `<div class="grid">` + list.map((b) => `
      <div class="card ${b.in_stock ? "" : "off"}" data-card="${b.id}">
        <div data-act="open" data-id="${b.id}">${coverHTML(b)}</div>
        <div class="card-body">
          <div class="card-title" data-act="open" data-id="${b.id}">${esc(b.title)}</div>
          <div class="card-author">${esc(b.author)}</div>
          <div class="price">${money(b.price)}</div>
          <div data-action="${b.id}">${actionHTML(b)}</div>
        </div>
      </div>`).join("") + `</div>`;
  }

  function viewList() {
    const cats = [{ id: 0, name: t("all") }].concat(S.categories.map((c) => ({ id: c.id, name: S.lang === "ru" ? c.name_ru : c.name_uz })));
    const s = S.shop;
    const banner = s && s.free_delivery_from ? `<div class="banner">🚚 ${esc(t("freeFrom", { sum: money(s.free_delivery_from) }))}</div>` : "";
    return `
      <div class="top">
        <div class="top-row">
          <div class="shop-name">📚 ${esc(s ? s.name : "")}</div>
          <button class="icon-btn" data-act="orders" title="${t("myOrders")}">📦</button>
          <button class="icon-btn" data-act="cart" title="${t("cart")}">🛒<span class="dot" data-cart-dot hidden></span></button>
        </div>
        <div class="search"><span>🔎</span><input id="q" type="search" enterkeyhint="search" placeholder="${t("search")}" value="${esc(S.q)}">
          <button class="clear" data-act="clearq" ${S.q ? "" : "hidden"}>×</button></div>
        <div class="chips">${cats.map((c) => `<button class="chip ${S.cat === c.id ? "active" : ""}" data-act="cat" data-id="${c.id}">${esc(c.name)}</button>`).join("")}</div>
      </div>
      ${banner}
      <div id="grid">${gridHTML()}</div>`;
  }

  function viewBook() {
    const b = S.byId.get(S.arg);
    if (!b) return `<div class="empty">${t("nothing")}</div>`;
    const cat = S.categories.find((c) => c.id === b.category_id);
    const specs = [
      [t("author"), b.author], [t("lang"), b.language], [t("pages"), b.pages], [t("cover"), b.cover_type],
    ].filter((r) => r[1]);
    return `<div class="page">${backBar()}
      <div class="book-hero">${coverHTML(b)}
        <div>
          ${cat ? `<div class="card-author">${esc(S.lang === "ru" ? cat.name_ru : cat.name_uz)}</div>` : ""}
          <h1>${esc(b.title)}</h1>
          <div class="author">${esc(b.author)}</div>
          <div class="price">${money(b.price)}</div>
          <div class="stock ${b.in_stock ? "ok" : "no"}">${b.in_stock ? "✓ " + t("inStock") : t("out")}</div>
          <div data-action="${b.id}">${actionHTML(b)}</div>
        </div>
      </div>
      ${b.description ? `<div class="section"><h3>${t("about")}</h3><div class="desc">${esc(b.description)}</div></div>` : ""}
      ${specs.length ? `<div class="section"><h3>${t("specs")}</h3><dl class="specs">${specs.map((r) => `<dt>${esc(r[0])}</dt><dd>${esc(r[1])}</dd>`).join("")}</dl></div>` : ""}
    </div>`;
  }

  function totalsHTML() {
    const sum = cartSum(), dp = deliveryPrice(sum), s = S.shop || {};
    let free = "";
    if (S.form.delivery_type === "delivery" && s.free_delivery_from) {
      const pct = Math.min(100, Math.round((sum / s.free_delivery_from) * 100));
      free = `<div class="free-note">${sum >= s.free_delivery_from ? t("freeOk") : t("freeLeft", { sum: money(s.free_delivery_from - sum) })}</div>
        <div class="progress"><div style="width:${pct}%"></div></div>`;
    }
    return `<div class="section">
      <div class="sum-row"><span>${t("items")} (${cartCount()})</span><span>${money(sum)}</span></div>
      ${S.form.delivery_type === "delivery" ? `<div class="sum-row"><span>${t("delivery")}</span><span>${dp ? money(dp) : t("free")}</span></div>` : ""}
      <div class="sum-row total"><span>${t("total")}</span><span>${money(sum + dp)}</span></div>
      ${free ? `<div style="margin-top:10px">${free}</div>` : ""}
    </div>`;
  }

  function viewCart() {
    const lines = cartLines();
    if (!lines.length) return `<div class="page">${backBar()}<div class="empty"><div class="big">🛒</div><b>${t("empty")}</b><br>${t("emptyHint")}<br><br>
      <button class="link-btn" data-act="home">${t("toCatalog")}</button></div></div>`;
    return `<div class="page">${backBar()}<div class="title">${t("cart")}</div>
      <div class="section" style="padding-top:2px;padding-bottom:2px">${lines.map((l) => `
        <div class="line">
          <div data-act="open" data-id="${l.book.id}">${coverHTML(l.book)}</div>
          <div class="info"><div class="card-title">${esc(l.book.title)}</div>
            <div class="card-author">${money(l.book.price)}</div>
            <div style="font-weight:700;margin-top:2px">${money(l.book.price * l.qty)}</div></div>
          <div data-action="${l.book.id}">${actionHTML(l.book)}</div>
        </div>`).join("")}
      </div>${totalsHTML()}</div>`;
  }

  function viewCheckout() {
    const f = S.form, e = S.errors, s = S.shop || {};
    const canRequestPhone = inTelegram && tg.requestContact && tg.isVersionAtLeast && tg.isVersionAtLeast("6.9");
    const seg = (name, options) => `<div class="segment">${options.map((o) =>
      `<button type="button" class="${f[name] === o[0] ? "on" : ""}" data-act="seg" data-name="${name}" data-val="${o[0]}">${o[1]}</button>`).join("")}</div>`;
    const payOpts = [["card", "💳 " + t("card")]].concat(s.cash_allowed ? [["cash", "💵 " + t("cash")]] : []);
    return `<div class="page">${backBar()}<div class="title">${t("checkoutTitle")}</div>
      <div class="section">
        <div class="field"><label>${t("name")}</label><input data-f="full_name" autocomplete="name" value="${esc(f.full_name)}">${e.full_name ? `<div class="err">${e.full_name}</div>` : ""}</div>
        <div class="field"><label>${t("phone")}</label><div class="row"><input data-f="phone" type="tel" inputmode="tel" autocomplete="tel" placeholder="+998 90 123 45 67" value="${esc(f.phone)}">
          ${canRequestPhone ? `<button type="button" class="small-btn" data-act="reqphone">📱 ${t("sharePhone")}</button>` : ""}</div>${e.phone ? `<div class="err">${e.phone}</div>` : ""}</div>
      </div>
      <div class="section">
        <div class="field"><label>${t("how")}</label>${seg("delivery_type", [["delivery", "🚚 " + t("delivery")], ["pickup", "🏬 " + t("pickup")]])}
          ${f.delivery_type === "delivery" && s.delivery_info ? `<div class="hint">${esc(s.delivery_info)}</div>` : ""}</div>
        ${f.delivery_type === "delivery"
          ? `<div class="field"><label>${t("onMap")}</label>
              <div class="map-wrap"><div id="map"></div><div class="map-pin">📍</div>
                <button type="button" class="map-me" data-act="locate" title="${t("myLocation")}">➤</button></div>
              <div class="hint" data-geo>${esc(S.geoLabel || (f.lat != null ? "" : t("mapHint")))}</div></div>
            <div class="field" style="margin-bottom:0"><label>${t("details")}</label><textarea data-f="address" placeholder="${t("detailsPh")}">${esc(f.address)}</textarea>${e.address ? `<div class="err">${e.address}</div>` : ""}</div>`
          : `<div class="hint">📍 ${t("pickupAt")}: ${esc(s.pickup_address)}<br>🕘 ${t("hours")}: ${esc(s.working_hours)}</div>`}
      </div>
      <div class="section">
        <div class="field"><label>${t("pay")}</label>${seg("payment_method", payOpts)}</div>
        <div class="field" style="margin-bottom:0"><label>${t("note")}</label><input data-f="note" value="${esc(f.note)}"></div>
      </div>
      ${totalsHTML()}</div>`;
  }

  function autoPayHTML(o) {
    const p = o.payment;
    if (p.status === "paid" || o.is_paid) {
      return `<div class="section" style="text-align:center"><div style="font-size:40px">✅</div><b>${t("paidOk")}</b><div class="hint">${t("paidHint")}</div></div>`;
    }
    if (p.status === "cancel") {
      return `<div class="section" style="text-align:center"><div style="font-size:36px">⌛</div><b>${t("expired")}</b><br><br>
        <button class="add" data-act="repay" style="max-width:240px">🔄 ${t("repay")}</button></div>`;
    }
    return `<div class="section card-pay"><h3>💳 ${t("payExact", { sum: money(p.amount) })}</h3>
        <div class="card-num"><span>${esc(p.card_number)}</span><button class="small-btn" style="height:32px" data-act="copy" data-val="${esc(String(p.card_number).replace(/\s/g, ""))}">${t("copy")}</button></div>
        <div class="sum-row" style="margin-top:8px"><b style="font-size:20px">${money(p.amount)}</b>
          <button class="small-btn" style="height:32px" data-act="copy" data-val="${p.amount}">${t("copy")}</button></div>
        ${p.amount !== o.total ? `<div class="err">⚠️ ${t("exactWarn")}</div>` : ""}
        <div class="hint" style="margin-top:10px"><span class="spinner" style="display:inline-block;width:12px;height:12px;border-width:2px;vertical-align:-1px"></span>
          <span data-countdown>${t("waiting", { time: countdown(p.expires_at) })}</span></div>
        <div class="hint">${t("autoHint")}</div></div>`;
  }

  function countdown(iso) {
    if (!iso) return "";
    const s = Math.max(0, Math.round((Date.parse(iso) - Date.now()) / 1000));
    return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0");
  }

  // While a TolovAPI payment is pending, tick the timer every second and ask the server every 3 seconds.
  let payTimer = null;
  function watchPayment() {
    clearInterval(payTimer);
    const o = S.lastOrder;
    if (!o || !o.payment || o.payment.status !== "pending") return;
    let tick = 0;
    payTimer = setInterval(async () => {
      if (S.view !== "done" || S.lastOrder !== o) { clearInterval(payTimer); return; }
      const el = document.querySelector("[data-countdown]");
      if (el) el.textContent = t("waiting", { time: countdown(o.payment.expires_at) });
      if (++tick % 3) return;
      try {
        const fresh = await api("/orders/" + o.id);
        if (fresh.payment && (fresh.payment.status !== "pending" || fresh.is_paid)) {
          S.lastOrder = Object.assign(o, fresh);
          clearInterval(payTimer);
          haptic(fresh.payment.status === "paid" ? "success" : "error");
          render();
        }
      } catch (_) { /* keep waiting */ }
    }, 1000);
  }

  async function repay() {
    const o = S.lastOrder;
    try {
      const fresh = await api("/orders/" + o.id + "/repay", { method: "POST" });
      S.lastOrder = Object.assign(o, fresh); render(); watchPayment();
    } catch (err) { toast(err.message || t("networkErr")); }
  }

  function viewDone() {
    const o = S.lastOrder;
    if (!o) return "";
    const card = o.payment ? autoPayHTML(o) : o.card ?`<div class="section card-pay"><h3>💳 ${t("payCard", { sum: money(o.total) })}</h3>
        <div class="card-num"><span>${esc(o.card.number)}</span><button class="small-btn" style="height:32px" data-act="copy" data-val="${esc(o.card.number.replace(/\s/g, ""))}">${t("copy")}</button></div>
        <div class="card-author">${esc(o.card.holder)}</div>
        <div class="hint" style="margin-top:10px">🧾 ${t("sendReceipt")}</div></div>`
      : `<div class="section">${t("cashNote")}</div>`;
    return `<div class="page"><div class="done"><div class="big">🎉</div><h2>${t("thanks")}</h2><div>${t("orderNo", { id: o.id })}</div></div>
      ${card}
      <div class="section">${o.items.map((i) => `<div class="sum-row"><span>${esc(i.title)} × ${i.quantity}</span><span>${money(i.price * i.quantity)}</span></div>`).join("")}
        <div class="sum-row total"><span>${t("total")}</span><span>${money(o.total)}</span></div></div></div>`;
  }

  function viewOrders() {
    const list = (S.me && S.me.orders) || null;
    let body;
    if (!list) body = `<div class="loading"><div class="spinner"></div></div>`;
    else if (!list.length) body = `<div class="empty"><div class="big">📦</div>${t("noOrders")}</div>`;
    else body = list.map((o) => `<div class="order">
        <div class="order-head"><span>#${o.id}</span><span>${esc(S.lang === "ru" ? o.status_label_ru : o.status_label)}</span></div>
        <div class="order-items">${o.items.map((i) => `${esc(i.title)} × ${i.quantity}`).join(", ")}</div>
        <div class="sum-row" style="margin-top:6px"><span class="card-author">${new Date(o.created_at + "Z").toLocaleDateString()}</span>
          <b>${money(o.total)}${o.is_paid ? " · ✓ " + t("paid") : ""}</b></div></div>`).join("");
    return `<div class="page">${backBar()}<div class="title">${t("myOrders")}</div>${body}</div>`;
  }

  const VIEWS = { list: viewList, book: viewBook, cart: viewCart, checkout: viewCheckout, done: viewDone, orders: viewOrders };

  function render() {
    $app.innerHTML = VIEWS[S.view]();
    syncChrome();
    if (S.view === "checkout" && S.form.delivery_type === "delivery") mountMap();
  }

  // --- delivery map (Leaflet + OpenStreetMap; the pin stays in the centre, the map moves under it) ---

  const TASHKENT = [41.3111, 69.2797];
  let leafletLoading = null, map = null, geoTimer = null;

  function loadLeaflet() {
    if (window.L) return Promise.resolve();
    if (leafletLoading) return leafletLoading;
    leafletLoading = new Promise((resolve, reject) => {
      const css = document.createElement("link");
      css.rel = "stylesheet"; css.href = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.css";
      document.head.appendChild(css);
      const js = document.createElement("script");
      js.src = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.js";
      js.onload = resolve; js.onerror = () => { leafletLoading = null; reject(); };
      document.head.appendChild(js);
    });
    return leafletLoading;
  }

  async function mountMap() {
    try { await loadLeaflet(); } catch (_) { return; } // no map: the address text field still works
    const el = document.getElementById("map");
    if (!el || el._leaflet_id) return;
    if (map) { map.remove(); map = null; }
    const has = S.form.lat != null;
    map = L.map(el, { zoomControl: false, attributionControl: true }).setView(has ? [S.form.lat, S.form.lon] : TASHKENT, has ? 17 : 12);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: "© OpenStreetMap" }).addTo(map);
    map.on("dragstart", () => { map._userMoved = true; });
    map.on("dragend zoomend", pickCenter); // only after the user has moved the map, so the default view is no "address"
    if (has && !S.geoLabel) reverseGeocode(S.form.lat, S.form.lon);
  }

  function pickCenter() {
    if (!map || !map._userMoved) return;
    const c = map.getCenter();
    setPoint(c.lat, c.lng, false);
  }

  function setPoint(lat, lon, moveMap) {
    S.form.lat = +lat.toFixed(6); S.form.lon = +lon.toFixed(6);
    if (S.errors.address) { delete S.errors.address; const err = document.querySelector("textarea[data-f=address] + .err"); if (err) err.remove(); }
    if (moveMap && map) { map._userMoved = true; map.setView([lat, lon], 17); }
    saveForm(); haptic("light");
    clearTimeout(geoTimer); geoTimer = setTimeout(() => reverseGeocode(S.form.lat, S.form.lon), 500);
  }

  async function reverseGeocode(lat, lon) {
    const label = document.querySelector("[data-geo]");
    try {
      const url = `https://nominatim.openstreetmap.org/reverse?format=jsonv2&zoom=18&lat=${lat}&lon=${lon}&accept-language=${S.lang === "ru" ? "ru" : "uz"}`;
      const data = await (await fetch(url)).json();
      const a = data.address || {};
      const parts = [[a.road, a.house_number].filter(Boolean).join(" "), a.neighbourhood || a.suburb || a.quarter, a.city || a.town || a.village || a.county];
      S.geoLabel = parts.filter(Boolean).join(", ") || data.display_name || "";
    } catch (_) {
      S.geoLabel = "";
    }
    if (S.form.lat === lat && label && document.body.contains(label)) label.textContent = "📍 " + (S.geoLabel || `${lat}, ${lon}`);
  }

  function locate() {
    toast(t("locating"));
    const fromBrowser = () => {
      if (!navigator.geolocation) { toast(t("locErr")); return; }
      navigator.geolocation.getCurrentPosition(
        (pos) => setPoint(pos.coords.latitude, pos.coords.longitude, true),
        (err) => toast(err && err.code === 1 ? t("locDenied") : t("locErr")),
        { enableHighAccuracy: true, timeout: 10000 });
    };
    const lm = tg && tg.LocationManager;
    if (!lm || !tg.isVersionAtLeast || !tg.isVersionAtLeast("8.0")) { fromBrowser(); return; }
    // Telegram's own location request (Bot API 8.0+): the same permission as sending a location in a chat
    lm.init(() => {
      if (!lm.isLocationAvailable) { fromBrowser(); return; }
      lm.getLocation((loc) => {
        if (loc && loc.latitude != null) { setPoint(loc.latitude, loc.longitude, true); return; }
        if (lm.isAccessRequested && !lm.isAccessGranted) { toast(t("locDenied")); try { lm.openSettings(); } catch (_) { /* old client */ } }
        else toast(t("locErr"));
      });
    });
  }

  // Update only the add/stepper blocks so search focus and scroll position stay put.
  function refreshActions(id) {
    const b = S.byId.get(id);
    document.querySelectorAll(`[data-action="${id}"]`).forEach((el) => { el.innerHTML = actionHTML(b); });
    if (S.view === "cart") { render(); return; }
    syncChrome();
  }

  // --- checkout -------------------------------------------------------------------------

  function validate() {
    const f = S.form, e = {};
    if (f.full_name.trim().length < 2) e.full_name = t("errName");
    const digits = f.phone.replace(/[\s()\-]/g, "");
    if (!/^\+?\d{9,15}$/.test(digits)) e.phone = t("errPhone");
    if (f.delivery_type === "delivery" && f.lat == null && f.address.trim().length < 5) e.address = t("errAddress");
    S.errors = e;
    return !Object.keys(e).length;
  }

  async function submitOrder() {
    if (S.sending) return;
    if (!validate()) { haptic("error"); render(); return; }
    if (!inTelegram && S.me === false) { toast(t("openInTg")); return; }
    S.sending = true; syncChrome();
    const payload = Object.assign({}, S.form, { items: cartLines().map((l) => ({ book_id: l.book.id, quantity: l.qty })) });
    delete payload.lat; delete payload.lon;
    if (S.form.delivery_type === "delivery" && S.form.lat != null) {
      payload.latitude = S.form.lat; payload.longitude = S.form.lon;
      // the street name from the map helps the courier when no details were typed
      if (!payload.address.trim() && S.geoLabel) payload.address = S.geoLabel;
    }
    try {
      const order = await api("/orders", { method: "POST", body: JSON.stringify(payload) });
      S.lastOrder = order; S.cart = {}; save(); saveForm(); S.form.note = "";
      if (S.me && S.me.orders) S.me.orders.unshift(order);
      haptic("success");
      S.stack = []; S.view = "done"; S.sending = false; render(); window.scrollTo(0, 0); watchPayment();
      loadCatalog(); // refresh stock numbers
    } catch (err) {
      S.sending = false; syncChrome(); haptic("error");
      toast(err.status === 401 ? t("openInTg") : err.status ? err.message : t("networkErr"));
      if (err.status === 409 || err.status === 422) loadCatalog();
    }
  }

  // --- events ---------------------------------------------------------------------------

  $app.addEventListener("click", (ev) => {
    const el = ev.target.closest("[data-act]");
    if (!el) return;
    const id = +el.dataset.id;
    switch (el.dataset.act) {
      case "inc": setQty(id, qty(id) + 1); if (qty(id) === 1) toast(t("added")); refreshActions(id); break;
      case "dec": setQty(id, qty(id) - 1); refreshActions(id); break;
      case "open": go("book", id); break;
      case "cart": go("cart"); break;
      case "orders": go("orders"); loadMe(); break;
      case "home": home(); break;
      case "back": back(); break;
      case "repay": repay(); break;
      case "locate": locate(); break;
      case "cat": S.cat = id; haptic("light"); render(); break;
      case "clearq": S.q = ""; render(); break;
      case "seg": S.form[el.dataset.name] = el.dataset.val; haptic("light"); render(); break;
      case "copy":
        (navigator.clipboard ? navigator.clipboard.writeText(el.dataset.val) : Promise.reject()).then(() => toast(t("copied")), () => {});
        haptic("light"); break;
      case "reqphone":
        tg.requestContact((ok, res) => {
          const phone = ok && res && res.responseUnsafe && res.responseUnsafe.contact && res.responseUnsafe.contact.phone_number;
          if (phone) { S.form.phone = phone.startsWith("+") ? phone : "+" + phone; delete S.errors.phone; saveForm(); render(); }
        });
        break;
    }
  });

  $app.addEventListener("input", (ev) => {
    const el = ev.target;
    if (el.id === "q") {
      S.q = el.value;
      document.getElementById("grid").innerHTML = gridHTML();
      const clear = document.querySelector('[data-act="clearq"]'); if (clear) clear.hidden = !S.q;
    } else if (el.dataset.f) {
      S.form[el.dataset.f] = el.value;
      if (S.errors[el.dataset.f]) { delete S.errors[el.dataset.f]; const err = el.parentElement.querySelector(".err") || el.closest(".field").querySelector(".err"); if (err) err.remove(); }
    }
  });
  $app.addEventListener("change", (ev) => { if (ev.target.dataset.f) saveForm(); });
  $app.addEventListener("keydown", (ev) => { if (ev.target.id === "q" && ev.key === "Enter") ev.target.blur(); });

  $fallback.addEventListener("click", onMain);

  // --- boot -----------------------------------------------------------------------------

  async function loadCatalog() {
    const data = await api("/catalog");
    S.shop = data.shop; S.categories = data.categories; S.books = data.books;
    S.byId = new Map(data.books.map((b) => [b.id, b]));
    if (S.form.payment_method === "cash" && !S.shop.cash_allowed) S.form.payment_method = "card";
    pruneCart();
    if (S.view !== "checkout") render(); else syncChrome();
  }

  async function loadMe() {
    try {
      S.me = await api("/me");
      const langChanged = !params.get("lang") && S.me.language && S.me.language !== S.lang;
      if (langChanged) { S.lang = S.me.language; document.documentElement.lang = S.lang; }
      if (!S.form.full_name) S.form.full_name = S.me.full_name || "";
      if (!S.form.phone) S.form.phone = S.me.phone || "";
      if (!S.form.address) S.form.address = S.me.address || "";
      if (S.form.lat == null && S.me.location) { S.form.lat = S.me.location[0]; S.form.lon = S.me.location[1]; }
      if (S.view === "orders" || (langChanged && S.shop && S.view !== "checkout")) render();
    } catch (_) {
      S.me = false;
      if (S.view === "orders") { S.me = { orders: [] }; render(); S.me = false; }
    }
  }

  if (tg) {
    tg.ready();
    tg.expand();
    try { tg.setHeaderColor("secondary_bg_color"); tg.setBackgroundColor("secondary_bg_color"); } catch (_) { /* old client */ }
    if (tg.MainButton) tg.MainButton.onClick(onMain);
    if (tg.BackButton) tg.BackButton.onClick(back);
    if (tg.enableClosingConfirmation && cartCount()) tg.enableClosingConfirmation();
  }
  document.documentElement.lang = S.lang;
  if (!inTelegram) document.body.classList.add("browser");

  loadMe();
  loadCatalog().catch(() => {
    $app.innerHTML = `<div class="empty"><div class="big">⚠️</div>${t("networkErr")}<br><br><button class="link-btn" onclick="location.reload()">↻</button></div>`;
  });
})();
