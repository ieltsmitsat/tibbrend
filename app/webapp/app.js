/* TibBrend — Telegram Mini App. Plain JS, no build step. */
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
      search: "Kitob, muallif yoki fan", all: "Barcha fanlar", slogan: "Tibbiyotni biz bilan boshla",
      ship: "Toshkentda kuryer, viloyatlarga pochta", add: "Savatga", out: "Tugagan", left: "{n} ta qoldi",
      cart: "Savat", cartBtn: "Savat · {n} ta · {sum}", empty: "Savat bo'sh", emptyHint: "Katalogdan kitob tanlang",
      toCatalog: "Katalogga qaytish", nothing: "Hech narsa topilmadi", items: "Kitoblar", delivery: "Yetkazib berish",
      free: "bepul", total: "Jami", checkout: "Rasmiylashtirish · {sum}", freeLeft: "Yana {sum} — yetkazib berish bepul",
      freeOk: "Yetkazib berish bepul", name: "Ism", phone: "Telefon", sharePhone: "Telegramdan olish",
      how: "Qabul qilish", pickup: "Olib ketish", courier: "Kuryer", post: "Pochta", address: "Manzil",
      courierHint: "Kuryer faqat Toshkent shahri ichida yetkazadi", postHint: "Viloyatlarga BTS yoki UzPost orqali yuboramiz, to'lov faqat karta bilan",
      postAddress: "Pochta manzili", postPh: "Viloyat, shahar/tuman, ko'cha, uy", errPost: "Manzilni to'liq yozing", addressPh: "Shahar, ko'cha, uy, mo'ljal",
      pay: "To'lov", card: "Karta", cash: "Naqd", note: "Izoh (ixtiyoriy)", order: "Buyurtma berish · {sum}",
      sending: "Yuborilmoqda…", errName: "Ismingizni yozing", errPhone: "Telefon raqam noto'g'ri",
      errAddress: "Xaritada belgilang yoki manzilni yozing", thanks: "Rahmat!",
      onMap: "Manzil xaritada", mapHint: "Xaritani suring: qizil belgi yetkazib berish nuqtasida tursin",
      details: "Uy, xonadon, mo'ljal", detailsPh: "Masalan: 12-uy, 45-xonadon, maktab yonida",
      locating: "Joylashuv aniqlanmoqda…", locErr: "Joylashuvni aniqlab bo'lmadi. Xaritada qo'lda belgilang.",
      locDenied: "Joylashuvga ruxsat berilmagan. Telegram sozlamalarida ruxsat bering yoki xaritada belgilang.",
      myLocation: "Mening joylashuvim", payNow: "To'lash", orderNo: "Buyurtma #{id} qabul qilindi",
      payCard: "Shu kartaga {sum} o'tkazing", copy: "Nusxa", copied: "Nusxa olindi",
      sendReceipt: "To'lovdan so'ng chek rasmini botga yuboring — bot sizni kutyapti.",
      cashNote: "Kuryer bilan bog'lanamiz, to'lov qabul qilganda.", close: "Botga qaytish",
      myOrders: "Buyurtmalarim", noOrders: "Hali buyurtma yo'q", back: "Orqaga", about: "Kitob haqida",
      specs: "Ma'lumot", lang: "Til", pages: "Bet", cover: "Muqova", subject: "Fan", inStock: "Sotuvda bor",
      pickupAt: "Olib ketish manzili", hours: "Ish vaqti", networkErr: "Internet bilan muammo, qayta urinib ko'ring",
      openInTg: "Buyurtma berish uchun do'konni Telegram botdan oching", added: "Savatga qo'shildi", paid: "to'langan",
      freeFrom: "{sum} dan ortiq buyurtmaga yetkazib berish bepul", checkoutTitle: "Rasmiylashtirish",
      payExact: "Aynan {sum} o'tkazing", waiting: "To'lov kutilmoqda… {time}", paidOk: "To'lov qabul qilindi",
      paidHint: "Buyurtma tasdiqlandi, tez orada yetkazamiz.", expired: "To'lov vaqti tugadi",
      repay: "Qayta to'lash", autoHint: "Pul tushishi bilan buyurtma o'zi tasdiqlanadi, chek kerak emas.",
      exactWarn: "Summa aynan shunday bo'lishi kerak, aks holda to'lov aniqlanmaydi.",
      catalog: "Katalog", accuracy: "aniqlik ±{m} m",
      lowAcc: "Joylashuv taxminiy (±{m} m). Xaritani surib, qizil belgini aniq uyingizga qo'ying.",
      allBooks: "Barcha kitoblar", results: "Qidiruv natijalari",
      count: "{n} ta",
      addToCart: "Savatga qo'shish", less: "Bittaga kamaytirish", more: "Yana bitta qo'shish", retry: "Qayta urinish", pcs: "{n} ta",
      savedAddr: "Oldingi manzillar", newAddr: "Yangi manzil", mapPoint: "Xaritadagi nuqta",
    },
    ru: {
      search: "Книга, автор или предмет", all: "Все предметы", slogan: "Начни медицину с нами",
      ship: "По Ташкенту курьер, в регионы почта", add: "В корзину", out: "Нет в наличии", left: "Осталось {n} шт",
      cart: "Корзина", cartBtn: "Корзина · {n} шт · {sum}", empty: "Корзина пуста", emptyHint: "Выберите книгу в каталоге",
      toCatalog: "В каталог", nothing: "Ничего не найдено", items: "Книги", delivery: "Доставка",
      free: "бесплатно", total: "Итого", checkout: "Оформить · {sum}", freeLeft: "Ещё {sum} — доставка бесплатно",
      freeOk: "Доставка бесплатно", name: "Имя", phone: "Телефон", sharePhone: "Из Telegram",
      how: "Получение", pickup: "Самовывоз", courier: "Курьер", post: "Почта", address: "Адрес",
      courierHint: "Курьер доставляет только по городу Ташкенту", postHint: "В регионы отправляем через BTS или UzPost, оплата только картой",
      postAddress: "Адрес для почты", postPh: "Область, город/район, улица, дом", errPost: "Напишите полный адрес", addressPh: "Город, улица, дом, ориентир",
      pay: "Оплата", card: "Карта", cash: "Наличные", note: "Комментарий (необязательно)", order: "Заказать · {sum}",
      sending: "Отправляем…", errName: "Укажите имя", errPhone: "Неверный номер телефона",
      errAddress: "Отметьте на карте или напишите адрес", thanks: "Спасибо!",
      onMap: "Адрес на карте", mapHint: "Двигайте карту: красная метка должна стоять на месте доставки",
      details: "Дом, квартира, ориентир", detailsPh: "Например: дом 12, кв. 45, возле школы",
      locating: "Определяем местоположение…", locErr: "Не удалось определить местоположение. Отметьте на карте.",
      locDenied: "Нет доступа к геолокации. Разрешите в настройках Telegram или отметьте на карте.",
      myLocation: "Моё местоположение", payNow: "Оплатить", orderNo: "Заказ #{id} принят",
      payCard: "Переведите {sum} на эту карту", copy: "Копировать", copied: "Скопировано",
      sendReceipt: "После оплаты отправьте фото чека боту — бот ждёт.",
      cashNote: "Курьер свяжется с вами, оплата при получении.", close: "Вернуться в бот",
      myOrders: "Мои заказы", noOrders: "Заказов пока нет", back: "Назад", about: "О книге",
      specs: "Информация", lang: "Язык", pages: "Страниц", cover: "Обложка", subject: "Предмет", inStock: "В наличии",
      pickupAt: "Адрес самовывоза", hours: "Время работы", networkErr: "Проблема с интернетом, попробуйте ещё раз",
      openInTg: "Чтобы оформить заказ, откройте магазин из Telegram-бота", added: "Добавлено в корзину", paid: "оплачен",
      freeFrom: "Бесплатная доставка при заказе от {sum}", checkoutTitle: "Оформление",
      payExact: "Переведите ровно {sum}", waiting: "Ожидаем оплату… {time}", paidOk: "Оплата получена",
      paidHint: "Заказ подтверждён, скоро доставим.", expired: "Время оплаты истекло",
      repay: "Оплатить снова", autoHint: "Как только деньги поступят, заказ подтвердится сам, чек не нужен.",
      exactWarn: "Сумма должна быть точно такой, иначе платёж не определится.",
      catalog: "Каталог", accuracy: "точность ±{m} м",
      lowAcc: "Местоположение примерное (±{m} м). Сдвиньте карту, чтобы красная метка стояла точно у дома.",
      allBooks: "Все книги", results: "Результаты поиска",
      count: "{n} шт",
      addToCart: "Добавить в корзину", less: "Убрать один", more: "Добавить ещё один", retry: "Повторить", pcs: "{n} шт",
      savedAddr: "Прежние адреса", newAddr: "Новый адрес", mapPoint: "Точка на карте",
    },
  };

  const S = {
    lang: params.get("lang") || ((tg && tg.initDataUnsafe && tg.initDataUnsafe.user && tg.initDataUnsafe.user.language_code) === "ru" ? "ru" : "uz"),
    shop: null, categories: [], books: [], byId: new Map(),
    cat: 0, q: "",
    cart: readJSON(CART_KEY, {}), // { bookId: qty }
    form: Object.assign({ full_name: "", phone: "", delivery_type: "delivery", address: "", post_address: "", payment_method: "card", note: "" }, readJSON(FORM_KEY, {})),
    errors: {}, me: null, stack: [], view: "list", arg: null, sending: false, lastOrder: null,
  };

  const $app = document.getElementById("app");
  const $toast = document.getElementById("toast");
  const $fallback = document.getElementById("fallback-main");
  // created here if missing: Telegram may keep an older cached index.html next to a newer app.js
  const $tabbar = document.getElementById("tabbar") || Object.assign(document.body.appendChild(document.createElement("nav")), { id: "tabbar", className: "tabbar", hidden: true });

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
  function money(n) { return String(Math.round(n || 0)).replace(/\B(?=(\d{3})+(?!\d))/g, "\u00a0") + (S.lang === "ru" ? "\u00a0сум" : "\u00a0so'm"); } // a sum never breaks across lines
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

  // Line icons (stroke paths, 24x24).
  const ICON = {
    search: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    minus: '<path d="M5 12h14"/>',
    x: '<path d="M18 6 6 18M6 6l12 12"/>',
    check: '<path d="M20 6 9 17l-5-5"/>',
    back: '<path d="m15 18-6-6 6-6"/>',
    book: '<path d="M2 4h6a4 4 0 0 1 4 4v13a3 3 0 0 0-3-3H2z"/><path d="M22 4h-6a4 4 0 0 0-4 4v13a3 3 0 0 1 3-3h7z"/>',
    bag: '<path d="M6 2 3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4z"/><path d="M3 6h18"/><path d="M16 10a4 4 0 0 1-8 0"/>',
    box: '<path d="m7.5 4.27 9 5.15"/><path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"/><path d="m3.3 7 8.7 5 8.7-5"/><path d="M12 22V12"/>',
    truck: '<path d="M14 18V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v11a1 1 0 0 0 1 1h2"/><path d="M15 18H9"/><path d="M19 18h2a1 1 0 0 0 1-1v-3.65a1 1 0 0 0-.22-.62l-3.48-4.35A1 1 0 0 0 17.52 8H14"/><circle cx="17" cy="18" r="2"/><circle cx="7" cy="18" r="2"/>',
    pin: '<path d="M12 21s7-6 7-11.5a7 7 0 1 0-14 0C5 15 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    receipt: '<path d="M5 3v18l2.5-1.5L10 21l2-1.5 2 1.5 2.5-1.5L19 21V3z"/><path d="M9 8h6M9 12h6"/>',
    cash: '<rect x="2" y="6" width="20" height="12" rx="2"/><circle cx="12" cy="12" r="2.5"/><path d="M6 12h.01M18 12h.01"/>',
    phone: '<rect x="6" y="2" width="12" height="20" rx="2"/><path d="M11 18h2"/>',
    alert: '<path d="M12 3 2 20h20z"/><path d="M12 10v4M12 17h.01"/>',
    locate: '<path d="M3 11 22 2l-9 19-2-8z"/>',
    grid: '<rect x="4" y="4" width="6.5" height="6.5" rx="1.5"/><rect x="13.5" y="4" width="6.5" height="6.5" rx="1.5"/><rect x="4" y="13.5" width="6.5" height="6.5" rx="1.5"/><rect x="13.5" y="13.5" width="6.5" height="6.5" rx="1.5"/>',
    body: '<circle cx="12" cy="5" r="2.5"/><path d="M12 8v7M5 10l7-1 7 1M12 15l-4 6M12 15l4 6"/>',
    heart: '<path d="M12 20C5 15 3 11.500 3 8.500a4.500 4.500 0 0 1 9-1 4.500 4.500 0 0 1 9 1c0 3-2 6.500-9 11.500z"/><path d="M6 11h3l1.500-3 2.500 6 1.500-3H18"/>',
    steth: '<path d="M6 3v6a4 4 0 0 0 8 0V3M10 13v3a4.500 4.500 0 0 0 9 0v-2"/><circle cx="19" cy="12" r="2"/>',
  };
  // Picture of a subject tile, by its Uzbek name; any other subject gets the book.
  const SUBJECTS = [[/anatom/i, "body"], [/kardio|ekg/i, "heart"], [/terap|ichki kasal/i, "steth"]];
  function catIcon(c) { return (SUBJECTS.find((s) => s[0].test(c.name_uz)) || [0, "book"])[1]; }

  // Heartbeat line in pixels: P wave, QRS complex, T wave, repeated past the widest screen.
  function ecg(y, amp, period, beats) {
    const at = (x, v) => `${(x * period / 100).toFixed(1)} ${(y - v * amp).toFixed(1)}`;
    let d = `M0 ${y}`;
    for (let i = 0; i < beats; i++) {
      const x = i * 100;
      d += `L${at(x + 14, 0)}Q${at(x + 20, .24)} ${at(x + 26, 0)}L${at(x + 34, 0)}L${at(x + 37, -.12)}L${at(x + 42, 1)}L${at(x + 47, -.3)}L${at(x + 50, 0)}` +
        `L${at(x + 60, 0)}Q${at(x + 69, .42)} ${at(x + 78, 0)}L${at(x + 100, 0)}`;
    }
    return `<path d="${d}"/>`;
  }
  const ECG_HEAD = `<svg class="ecg" aria-hidden="true">${ecg(42, 36, 127, 20)}</svg>`;
  const ECG_BOOK = `<svg class="ecg" aria-hidden="true">${ecg(100, 90, 190, 14)}</svg>`;
  const ECG_COVER = `<svg viewBox="0 0 100 40">${ecg(30, 26, 100, 1)}</svg>`;
  function ic(name) {
    return `<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICON[name]}</svg>`;
  }
  const PIN = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 22.5s7.5-6.4 7.5-12.5a7.5 7.5 0 1 0-15 0c0 6.1 7.5 12.5 7.5 12.5z" fill="#a3312c" stroke="#fff" stroke-width="1.4"/><circle cx="12" cy="10" r="2.8" fill="#fff"/></svg>';

  // Books without a picture get a drawn cover: a colour pair picked from the title, the title, a heartbeat, the author.
  const COVERS = [["#0e2a52", "#ff6b5e"], ["#123f4a", "#f1a35c"], ["#1f5fa8", "#cfe6ff"], ["#8c1d2b", "#ffd0c4"], ["#3b2a63", "#ff9fb0"], ["#2b2b2e", "#f26a0f"]];
  function palette(b) { let h = 0; for (const ch of b.title) h = (h * 31 + ch.charCodeAt(0)) >>> 0; return COVERS[h % COVERS.length]; }
  function coverHTML(b) {
    const [c1, c2] = palette(b);
    // the longest word has to fit on one line of the cover
    const size = Math.max(6.5, Math.min(11.5, 100 / Math.max(...b.title.split(/\s+/).map((w) => w.length)))).toFixed(1);
    const img = b.image_url ? `<img src="${esc(b.image_url)}" alt="" loading="lazy" onerror="this.remove()">` : "";
    return `<div class="cover" style="--c1:${c1};--c2:${c2}"><div class="gen" aria-hidden="true"><div class="t" style="font-size:${size}cqw">${esc(b.title)}</div>${ECG_COVER}` +
      `<div class="a">${esc(b.author)}</div></div>${img}</div>`;
  }
  function stockNote(b) { return !b.in_stock ? t("out") : b.stock <= 3 ? t("left", { n: b.stock }) : ""; }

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
    if (S.form.delivery_type === "pickup" || !S.shop) return 0;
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

  // v: "card" (+ in the list), "full" (big button on the book page), "line" (cart row stepper)
  function actionHTML(b, v) {
    const q = qty(b.id), wide = v === "full";
    if (!b.in_stock && !q) {
      return wide ? `<button class="btn" disabled>${t("out")}</button>` : `<button class="add-round" disabled aria-label="${t("out")}">${ic("x")}</button>`;
    }
    if (!q) {
      return wide ? `<button class="btn" data-act="inc" data-id="${b.id}">${ic("bag")}${t("addToCart")}</button>`
        : `<button class="add-round" data-act="inc" data-id="${b.id}" aria-label="${t("add")}: ${esc(b.title)}">${ic("plus")}</button>`;
    }
    return `<div class="stepper${wide ? " wide" : ""}"><button data-act="dec" data-id="${b.id}" aria-label="${t("less")}">${ic("minus")}</button>` +
      `<span aria-live="polite">${wide ? t("pcs", { n: q }) : q}</span>` +
      `<button data-act="inc" data-id="${b.id}" ${q >= b.stock ? "disabled" : ""} aria-label="${t("more")}">${ic("plus")}</button></div>`;
  }
  function actionSlot(b, v) { return `<div data-action="${b.id}" data-v="${v}">${actionHTML(b, v)}</div>`; }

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
    renderTabbar(n);
  }

  // Bottom menu: catalog, cart and my orders are always one tap away (hidden while ordering / paying).
  const TAB_OF = { list: "list", book: "list", cart: "cart", orders: "orders" };
  let shownCount = 0;
  function renderTabbar(n) {
    const active = TAB_OF[S.view];
    $tabbar.hidden = !active;
    document.body.classList.toggle("has-tabs", !!active);
    if (!active) return;
    const tab = (key, ico, label, extra) =>
      `<button type="button" class="${active === key ? "on" : ""}" ${active === key ? 'aria-current="page"' : ""} data-tab="${key}"><span class="ico">${ico}${extra || ""}</span>${label}</button>`;
    $tabbar.innerHTML = tab("list", ic("book"), t("catalog")) +
      tab("cart", ic("bag"), t("cart"), n ? `<span class="dot${n !== shownCount ? " bump" : ""}">${n}</span>` : "") +
      tab("orders", ic("box"), t("myOrders"));
    shownCount = n;
  }

  function openTab(key) {
    haptic("light");
    S.stack = []; S.view = key; S.arg = null; render(); window.scrollTo(0, 0);
    if (key === "orders") loadMe();
  }

  // --- views ----------------------------------------------------------------------------

  function backBar(cls) { return inTelegram ? "" : `<button class="link-btn ${cls || ""}" data-act="back" style="margin-bottom:8px">${ic("back")}${t("back")}</button>`; }

  function filteredBooks() {
    const words = norm(S.q).split(/\s+/).filter(Boolean);
    return S.books.filter((b) => {
      if (S.cat && b.category_id !== S.cat) return false;
      if (!words.length) return true;
      const cat = S.categories.find((c) => c.id === b.category_id);
      const hay = norm([b.title, b.author, b.keywords, b.description, cat && cat.name_uz, cat && cat.name_ru].join(" "));
      return words.every((w) => hay.includes(w));
    }).sort((a, b) => (b.in_stock - a.in_stock));
  }

  function catName(c) { return S.lang === "ru" ? c.name_ru : c.name_uz; }

  // Section heading + book list; re-rendered on its own while the customer types in the search field.
  function gridHTML() {
    const list = filteredBooks();
    const cat = S.cat && S.categories.find((c) => c.id === S.cat);
    const head = `<div class="sec-head"><h2>${esc(S.q ? t("results") : cat ? catName(cat) : t("allBooks"))}</h2><span>${t("count", { n: list.length })}</span></div>`;
    if (!list.length) return head + `<div class="empty"><div class="big">${ic("search")}</div><b>${t("nothing")}</b>
      <button class="btn ghost" data-act="showall">${t("allBooks")}</button></div>`;
    return head + `<div class="grid">` + list.map((b) => `
      <div class="card ${b.in_stock ? "" : "off"}">
        <div class="thumb" data-act="open" data-id="${b.id}">${coverHTML(b)}</div>
        <button type="button" class="card-title" data-act="open" data-id="${b.id}">${esc(b.title)}</button>
        <div class="card-author">${esc(b.author)}</div>
        ${stockNote(b) ? `<div class="card-stock">${stockNote(b)}</div>` : ""}
        <div class="card-foot"><div class="price">${money(b.price)}</div>${actionSlot(b, "card")}</div>
      </div>`).join("") + `</div>`;
  }

  function viewList() {
    const cats = [{ id: 0, name: t("all"), icon: "grid" }].concat(S.categories.map((c) => ({ id: c.id, name: catName(c), icon: catIcon(c) })));
    const free = S.shop && S.shop.free_delivery_from;
    return `
      <header class="head">
        <h1 class="logo"><span>Tib</span>Brend</h1>
        <p class="slogan">${t("slogan")}</p>
        ${ECG_HEAD}
        <label class="search">${ic("search")}<input id="q" type="search" enterkeyhint="search" aria-label="${t("search")}" placeholder="${t("search")}" value="${esc(S.q)}">
        <button type="button" class="clear" data-act="clearq" ${S.q ? "" : "hidden"} aria-label="${t("allBooks")}">${ic("x")}</button></label>
      </header>
      <div class="chips">${cats.map((c) => `<button class="chip ${S.cat === c.id ? "active" : ""}" aria-pressed="${S.cat === c.id}" data-act="cat" data-id="${c.id}"><i>${ic(c.icon)}</i>${esc(c.name)}</button>`).join("")}</div>
      ${free ? `<div class="free-line">${ic("truck")}<span>${t("freeFrom", { sum: money(free) })}</span></div>` : ""}
      <div id="grid">${gridHTML()}</div>`;
  }

  function viewBook() {
    const b = S.byId.get(S.arg);
    if (!b) return `<div class="empty">${t("nothing")}</div>`;
    const cat = S.categories.find((c) => c.id === b.category_id);
    const specs = [
      [t("subject"), cat && catName(cat)], [t("lang"), b.language], [t("pages"), b.pages], [t("cover"), b.cover_type],
    ].filter((r) => r[1]);
    return `<div class="page">
      <div class="book-top">${ECG_BOOK}${backBar("back")}${coverHTML(b)}</div>
      <div class="book-info">
        <h1>${esc(b.title)}</h1>
        <div class="author">${esc(b.author)}</div>
      </div>
      <div class="buy">
        <div class="buy-row"><div class="price">${money(b.price)}</div>
          <div class="stock ${!b.in_stock ? "no" : stockNote(b) ? "low" : "ok"}">${stockNote(b) || ic("check") + t("inStock")}</div></div>
        ${actionSlot(b, "full")}
        <div class="ship">${ic("truck")}<span>${t("ship")}</span></div>
      </div>
      ${b.description ? `<div class="plain"><h2>${t("about")}</h2><div class="desc">${esc(b.description)}</div></div>` : ""}
      ${specs.length ? `<div class="plain"><h2>${t("specs")}</h2><dl class="specs">${specs.map((r) => `<dt>${esc(r[0])}</dt><dd>${esc(r[1])}</dd>`).join("")}</dl></div>` : ""}
    </div>`;
  }

  function totalsHTML() {
    const sum = cartSum(), dp = deliveryPrice(sum), s = S.shop || {};
    let free = "";
    if (S.form.delivery_type !== "pickup" && s.free_delivery_from) {
      const pct = Math.min(100, Math.round((sum / s.free_delivery_from) * 100));
      free = `<div class="free-note">${ic("truck")}${sum >= s.free_delivery_from ? t("freeOk") : t("freeLeft", { sum: money(s.free_delivery_from - sum) })}</div>
        <div class="progress"><div style="width:${pct}%"></div></div>`;
    }
    return `<div class="section">
      <div class="sum-row"><span>${t("items")} (${cartCount()})</span><span>${money(sum)}</span></div>
      ${S.form.delivery_type !== "pickup" ? `<div class="sum-row"><span>${t("delivery")}</span><span>${dp ? money(dp) : t("free")}</span></div>` : ""}
      <div class="sum-row total"><span>${t("total")}</span><span>${money(sum + dp)}</span></div>
      ${free ? `<div style="margin-top:10px">${free}</div>` : ""}
    </div>`;
  }

  function viewCart() {
    const lines = cartLines();
    if (!lines.length) return `<div class="page">${backBar()}<div class="empty"><div class="big">${ic("bag")}</div><b>${t("empty")}</b>${t("emptyHint")}<br>
      <button class="btn" data-act="home">${ic("book")}${t("toCatalog")}</button></div></div>`;
    return `<div class="page">${backBar()}<h1 class="title">${t("cart")}<small>${t("pcs", { n: cartCount() })}</small></h1>
      <div class="section" style="padding-top:4px;padding-bottom:4px">${lines.map((l) => `
        <div class="line">
          <div data-act="open" data-id="${l.book.id}">${coverHTML(l.book)}</div>
          <div class="info"><button type="button" class="card-title" data-act="open" data-id="${l.book.id}">${esc(l.book.title)}</button>
            <div class="card-author">${esc(l.book.author)}</div>
            <span class="price">${money(l.book.price * l.qty)}</span></div>
          ${actionSlot(l.book, "line")}
        </div>`).join("")}
      </div>${totalsHTML()}</div>`;
  }

  function viewCheckout() {
    const f = S.form, e = S.errors, s = S.shop || {};
    const canRequestPhone = inTelegram && tg.requestContact && tg.isVersionAtLeast && tg.isVersionAtLeast("6.9");
    const seg = (name, options) => `<div class="segment" role="group" aria-label="${t(name === "delivery_type" ? "how" : "pay")}">${options.map((o) =>
      `<button type="button" class="${f[name] === o[0] ? "on" : ""}" aria-pressed="${f[name] === o[0]}" data-act="seg" data-name="${name}" data-val="${o[0]}">${o[1]}</button>`).join("")}</div>`;
    const err = (key) => e[key] ? `<div class="err" id="err-${key}">${e[key]}</div>` : "";
    const attrs = (key) => `id="f-${key}" data-f="${key}"${e[key] ? ` aria-invalid="true" aria-describedby="err-${key}"` : ""}`;
    const payOpts = [["card", t("card")]].concat(s.cash_allowed && f.delivery_type !== "post" ? [["cash", t("cash")]] : []);
    return `<div class="page">${backBar()}<h1 class="title">${t("checkoutTitle")}</h1>
      <div class="section">
        <div class="field"><label for="f-full_name">${t("name")}</label><input ${attrs("full_name")} autocomplete="name" value="${esc(f.full_name)}">${err("full_name")}</div>
        <div class="field"><label for="f-phone">${t("phone")}</label><div class="row"><input ${attrs("phone")} type="tel" inputmode="tel" autocomplete="tel" placeholder="+998 90 123 45 67" value="${esc(f.phone)}">
          ${canRequestPhone ? `<button type="button" class="small-btn" data-act="reqphone">${ic("phone")}${t("sharePhone")}</button>` : ""}</div>${err("phone")}</div>
      </div>
      <div class="section">
        <div class="field"><div class="lab">${t("how")}</div>${seg("delivery_type", [["delivery", t("courier")], ["post", t("post")], ["pickup", t("pickup")]])}
          ${f.delivery_type !== "pickup" ? `<div class="hint">${t(f.delivery_type === "post" ? "postHint" : "courierHint")}</div>` : ""}
          ${f.delivery_type !== "pickup" && s.delivery_info ? `<div class="hint">${esc(s.delivery_info)}</div>` : ""}</div>
        ${f.delivery_type === "delivery"
          ? `${savedHTML()}<div class="field"><div class="lab">${t("onMap")}</div>
              <div class="map-wrap"><div id="map"></div><div class="map-pin">${PIN}</div>
                <div class="map-acc" data-acc ${S.form.acc ? "" : "hidden"}>${S.form.acc ? t("accuracy", { m: S.form.acc }) : ""}</div>
                <button type="button" class="map-me ${locating ? "busy" : ""}" data-act="locate" title="${t("myLocation")}" aria-label="${t("myLocation")}">${ic("locate")}</button></div>
              <div class="hint" data-geo>${esc(S.geoLabel || (f.lat != null ? "" : t("mapHint")))}</div></div>
            <div class="field"><label for="f-address">${t("details")}</label><textarea ${attrs("address")} placeholder="${t("detailsPh")}">${esc(f.address)}</textarea>${err("address")}</div>`
          : f.delivery_type === "post"
          ? `<div class="field"><label for="f-post_address">${t("postAddress")}</label><textarea ${attrs("post_address")} placeholder="${t("postPh")}">${esc(f.post_address)}</textarea>${err("post_address")}</div>`
          : `<div class="hint with-i">${ic("pin")}<span>${t("pickupAt")}: ${esc(s.pickup_address)}</span></div><div class="hint with-i">${ic("clock")}<span>${t("hours")}: ${esc(s.working_hours)}</span></div>`}
      </div>
      <div class="section">
        <div class="field"><div class="lab">${t("pay")}</div>${seg("payment_method", payOpts)}</div>
        <div class="field"><label for="f-note">${t("note")}</label><input ${attrs("note")} value="${esc(f.note)}"></div>
      </div>
      ${totalsHTML()}</div>`;
  }

  // --- addresses of earlier orders (from /me) ---

  function savedAddresses() { return (S.me && S.me.addresses) || []; }
  // Which saved address the form holds now; -1 = a new one.
  function savedIndex() {
    const f = S.form;
    return savedAddresses().findIndex((a) => a.text === f.address.trim() && (a.location
      ? f.lat != null && Math.abs(a.location[0] - f.lat) < 1e-6 && Math.abs(a.location[1] - f.lon) < 1e-6 : f.lat == null));
  }
  function savedHTML() {
    const list = savedAddresses(), on = savedIndex();
    if (!list.length) return "";
    const row = (i, text) => `<button type="button" class="addr ${on === i ? "on" : ""}" data-act="addr" data-id="${i}" aria-pressed="${on === i}"><i></i><span>${esc(text)}</span></button>`;
    return `<div class="field"><div class="lab">${t("savedAddr")}</div><div class="addrs">${list.map((a, i) =>
      row(i, a.text || `${t("mapPoint")} ${a.location.map((c) => c.toFixed(4)).join(", ")}`)).join("")}${row(-1, t("newAddr"))}</div></div>`;
  }
  function markSaved() {
    const on = savedIndex();
    document.querySelectorAll(".addr").forEach((el) => { el.classList.toggle("on", +el.dataset.id === on); el.setAttribute("aria-pressed", +el.dataset.id === on); });
  }
  function pickSaved(i) {
    const a = savedAddresses()[i] || { text: "", location: null };
    locateRun++; locating = false; clearTimeout(geoTimer); // a running GPS search must not move the chosen address
    autoLocated = i >= 0; // a new address starts from the customer's position again
    S.form.address = a.text; S.form.lat = a.location ? a.location[0] : null; S.form.lon = a.location ? a.location[1] : null; S.form.acc = null;
    S.geoLabel = ""; delete S.errors.address;
    saveForm(); haptic("light"); render();
  }

  function autoPayHTML(o) {
    const p = o.payment;
    if (p.status === "paid" || o.is_paid) {
      return `<div class="section state"><div class="big ok">${ic("check")}</div><b>${t("paidOk")}</b><div class="hint">${t("paidHint")}</div></div>`;
    }
    if (p.status === "cancel") {
      return `<div class="section state"><div class="big">${ic("clock")}</div><b>${t("expired")}</b>
        <button class="btn" data-act="repay">${t("repay")}</button></div>`;
    }
    return `<div class="section card-pay"><h2>${t("payExact", { sum: money(p.amount) })}</h2>
        <div class="bank-card"><div class="lbl">${t("card")}</div>
          <div class="card-num"><span>${esc(p.card_number)}</span><button class="small-btn" data-act="copy" data-val="${esc(String(p.card_number).replace(/\s/g, ""))}">${t("copy")}</button></div></div>
        <div class="amount-row"><b>${money(p.amount)}</b>
          <button class="small-btn" data-act="copy" data-val="${p.amount}">${t("copy")}</button></div>
        ${p.amount !== o.total ? `<div class="hint with-i warn">${ic("alert")}<span>${t("exactWarn")}</span></div>` : ""}
        <div class="wait"><span class="spinner"></span><span data-countdown>${t("waiting", { time: countdown(p.expires_at) })}</span></div>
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
    const card = o.payment ? autoPayHTML(o) : o.card ? `<div class="section card-pay"><h2>${t("payCard", { sum: money(o.total) })}</h2>
        <div class="bank-card"><div class="lbl">${t("card")}</div>
          <div class="card-num"><span>${esc(o.card.number)}</span><button class="small-btn" data-act="copy" data-val="${esc(o.card.number.replace(/\s/g, ""))}">${t("copy")}</button></div>
          <div class="lbl" style="opacity:.85">${esc(o.card.holder)}</div></div>
        <div class="hint with-i">${ic("receipt")}<span>${t("sendReceipt")}</span></div></div>`
      : `<div class="section with-i">${ic("cash")}<span>${t("cashNote")}</span></div>`;
    return `<div class="page"><div class="done"><div class="ok">${ic("check")}</div><h1>${t("thanks")}</h1><p>${t("orderNo", { id: o.id })}</p></div>
      ${card}
      <div class="section">${o.items.map((i) => `<div class="sum-row"><span>${esc(i.title)} × ${i.quantity}</span><span>${money(i.price * i.quantity)}</span></div>`).join("")}
        <div class="sum-row total"><span>${t("total")}</span><span>${money(o.total)}</span></div></div></div>`;
  }

  function viewOrders() {
    const list = (S.me && S.me.orders) || null;
    let body;
    if (S.me === false) {
      body = `<div class="empty"><div class="big">${ic("alert")}</div><b>${t(S.meStatus === 401 ? "openInTg" : "networkErr")}</b>
        ${S.meStatus === 401 ? "" : `<button class="btn" data-act="retryme">${t("retry")}</button>`}</div>`;
    } else if (!list) body = `<div class="loading"><div class="spinner"></div></div>`;
    else if (!list.length) body = `<div class="empty"><div class="big">${ic("box")}</div><b>${t("noOrders")}</b>
      <button class="btn" data-act="home">${ic("book")}${t("toCatalog")}</button></div>`;
    else body = list.map((o) => `<div class="order">
        <div class="order-head"><b>#${o.id}</b><span class="pill st-${esc(o.status)}">${esc((S.lang === "ru" ? o.status_label_ru : o.status_label).replace(/^[^\p{L}]+/u, ""))}</span></div>
        <div class="order-items">${o.items.map((it) => `${esc(it.title)} × ${it.quantity}`).join(", ")}</div>
        <div class="order-foot"><span>${new Date(o.created_at + "Z").toLocaleDateString("ru-RU")}${o.is_paid ? ` · <span class="paid-tag">${ic("check")}${t("paid")}</span>` : ""}</span>
          <b>${money(o.total)}</b></div>
        ${canPay(o) ? `<button class="btn" data-act="payorder" data-id="${o.id}">${t("payNow")}</button>` : ""}</div>`).join("");
    return `<div class="page">${backBar()}<h1 class="title">${t("myOrders")}</h1>${body}</div>`;
  }

  function canPay(o) {
    return !!(S.shop && S.shop.auto_pay) && o.payment_method === "card" && !o.is_paid && o.status === "new";
  }

  // Unpaid card order from "my orders": reuse a live reservation, otherwise ask for a fresh one.
  async function payOrder(id) {
    const o = ((S.me && S.me.orders) || []).find((x) => x.id === id);
    if (!o) return;
    const live = o.payment && o.payment.status === "pending" && o.payment.expires_at && Date.parse(o.payment.expires_at) > Date.now();
    try {
      const fresh = live ? o : await api("/orders/" + id + "/repay", { method: "POST" });
      Object.assign(o, fresh);
      S.lastOrder = o; go("done"); watchPayment();
    } catch (err) { toast(err.message || t("networkErr")); }
  }

  const VIEWS = { list: viewList, book: viewBook, cart: viewCart, checkout: viewCheckout, done: viewDone, orders: viewOrders };

  let shownView = "";
  function render() {
    const view = S.view + ":" + S.arg;
    $app.classList.toggle("enter", view !== shownView);
    shownView = view;
    keepFocus(() => { $app.innerHTML = VIEWS[S.view](); });
    syncChrome();
    if (S.view === "checkout" && S.form.delivery_type === "delivery") mountMap();
  }

  // The pressed button is redrawn with its block; give keyboard focus to its replacement.
  function keepFocus(update) {
    const el = document.activeElement, d = (el && el.dataset) || {};
    update();
    if (!d.act || el.isConnected) return;
    const same = [...$app.querySelectorAll("button:not(:disabled)")].filter((b) => b.dataset.id === d.id && b.dataset.val === d.val);
    const next = same.find((b) => b.dataset.act === d.act) || (d.id && same[0]);
    if (next) next.focus({ preventScroll: true });
  }

  function refreshGrid() {
    document.getElementById("grid").innerHTML = gridHTML();
    const clear = document.querySelector('[data-act="clearq"]'); if (clear) clear.hidden = !S.q;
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

  let accCircle = null, autoLocated = false;

  async function mountMap() {
    try { await loadLeaflet(); } catch (_) { return; } // no map: the address text field still works
    const el = document.getElementById("map");
    if (!el || el._leaflet_id) return;
    if (map) { map.remove(); map = null; accCircle = null; }
    const has = S.form.lat != null;
    map = L.map(el, { zoomControl: false, attributionControl: true }).setView(has ? [S.form.lat, S.form.lon] : TASHKENT, has ? 17 : 12);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: "© OpenStreetMap" }).addTo(map);
    map.on("dragstart", () => { map._userMoved = true; map._dragged = true; });
    map.on("dragend zoomend", pickCenter); // only after the user has moved the map, so the default view is no "address"
    if (has) { drawAccuracy(); if (!S.geoLabel) reverseGeocode(S.form.lat, S.form.lon); }
    maybeAutoLocate();
  }

  // Put the pin on the customer's current position by itself, once, when there is no point yet
  // (a point saved from an earlier order is kept). Waits for /me so that saved point can arrive first.
  function maybeAutoLocate() {
    if (autoLocated || S.me === null || S.form.lat != null || savedIndex() >= 0) return;
    if (S.view !== "checkout" || S.form.delivery_type !== "delivery" || !document.getElementById("map")) return;
    autoLocated = true;
    locate(true);
  }

  function pickCenter() {
    if (!map || !map._userMoved || locating) return;
    const c = map.getCenter();
    if (S.form.lat != null && Math.abs(c.lat - S.form.lat) < 1e-6 && Math.abs(c.lng - S.form.lon) < 1e-6) return;
    if (map._dragged) S.form.acc = null; // the customer placed the pin by hand: that is the exact point
    setPoint(c.lat, c.lng, false);
  }

  function clearError(key) {
    delete S.errors[key];
    const err = document.getElementById("err-" + key), input = document.getElementById("f-" + key);
    if (err) err.remove();
    if (input) { input.removeAttribute("aria-invalid"); input.removeAttribute("aria-describedby"); }
  }

  function setPoint(lat, lon, moveMap, accuracy) {
    S.form.lat = +lat.toFixed(6); S.form.lon = +lon.toFixed(6);
    if (accuracy !== undefined) S.form.acc = accuracy ? Math.round(accuracy) : null;
    if (S.errors.address) { clearError("address"); }
    if (moveMap && map) {
      map._userMoved = true; map._dragged = false;
      // zoom so the whole uncertainty fits: a precise GPS fix lands on the house, a rough one shows the area
      const zoom = !S.form.acc || S.form.acc <= 40 ? 18 : S.form.acc <= 150 ? 17 : S.form.acc <= 600 ? 15 : 14;
      map.setView([S.form.lat, S.form.lon], zoom);
    }
    drawAccuracy(); markSaved();
    saveForm(); haptic("light");
    clearTimeout(geoTimer); geoTimer = setTimeout(() => reverseGeocode(S.form.lat, S.form.lon), 500);
  }

  function drawAccuracy() {
    const badge = document.querySelector("[data-acc]");
    if (badge) { badge.hidden = !S.form.acc; badge.textContent = S.form.acc ? t("accuracy", { m: S.form.acc }) : ""; }
    if (!map || !window.L) return;
    if (accCircle) { accCircle.remove(); accCircle = null; }
    if (S.form.acc && S.form.lat != null) {
      accCircle = L.circle([S.form.lat, S.form.lon], { radius: S.form.acc, color: "#a3312c", weight: 1, fillOpacity: 0.12, interactive: false }).addTo(map);
    }
  }

  async function reverseGeocode(lat, lon) {
    const label = document.querySelector("[data-geo]");
    let found = "";
    try {
      const url = `https://nominatim.openstreetmap.org/reverse?format=jsonv2&zoom=18&lat=${lat}&lon=${lon}&accept-language=${S.lang === "ru" ? "ru" : "uz"}`;
      const data = await (await fetch(url)).json();
      const a = data.address || {};
      const parts = [[a.road, a.house_number].filter(Boolean).join(" "), a.neighbourhood || a.suburb || a.quarter, a.city || a.town || a.village || a.county];
      found = parts.filter(Boolean).join(", ") || data.display_name || "";
    } catch (_) { /* no street name: the coordinates are shown */ }
    if (S.form.lat !== lat || S.form.lon !== lon) return; // another point was chosen meanwhile
    S.geoLabel = found;
    if (label && document.body.contains(label)) label.textContent = S.geoLabel || `${lat}, ${lon}`;
  }

  const GOOD_ACCURACY = 30;   // metres: stop refining once the fix is this good
  const WATCH_MS = 12000;     // keep listening this long for a better GPS fix
  let locating = false, locateRun = 0;

  function setLocating(on) {
    locating = on;
    const btn = document.querySelector('[data-act="locate"]');
    if (btn) btn.classList.toggle("busy", on);
  }

  // silent = automatic attempt when the map opens: no error toasts, never opens settings.
  function locate(silent) {
    if (locating) return;
    const run = ++locateRun;
    setLocating(true);
    if (!silent) toast(t("locating"));
    let best = null;
    const accept = (lat, lon, acc) => {
      if (run !== locateRun) return false;
      if (best && acc && best.acc && acc >= best.acc) return false; // only ever move to a more precise fix
      best = { lat, lon, acc: acc || null };
      setPoint(lat, lon, true, best.acc);
      return true;
    };
    const finish = (errKey) => {
      if (run !== locateRun) return;
      setLocating(false);
      if (best) {
        if (best.acc && best.acc > 100) toast(t("lowAcc", { m: Math.round(best.acc) }));
      } else if (!silent && errKey) toast(t(errKey));
    };

    // Browser / WebView GPS: the first fix is often a rough Wi-Fi or cell estimate, so keep watching and
    // take better fixes as they come, until one is precise enough or the time is up.
    const fromBrowser = () => {
      if (!navigator.geolocation) { finish("locErr"); return; }
      let watchId = null, timer = null;
      const stop = (errKey) => {
        if (watchId !== null) navigator.geolocation.clearWatch(watchId);
        clearTimeout(timer); watchId = null; finish(errKey);
      };
      watchId = navigator.geolocation.watchPosition(
        (pos) => {
          accept(pos.coords.latitude, pos.coords.longitude, pos.coords.accuracy);
          if (pos.coords.accuracy && pos.coords.accuracy <= GOOD_ACCURACY) stop();
        },
        (err) => { if (!best || (err && err.code === 1)) stop(err && err.code === 1 ? "locDenied" : "locErr"); },
        { enableHighAccuracy: true, maximumAge: 0, timeout: WATCH_MS });
      timer = setTimeout(() => stop(best ? null : "locErr"), WATCH_MS + 500);
    };

    const lm = tg && tg.LocationManager;
    if (!lm || !tg.isVersionAtLeast || !tg.isVersionAtLeast("8.0")) { fromBrowser(); return; }
    // Telegram's own location request (Bot API 8.0+): the device GPS, same permission as sending a location in a chat
    const fromTelegram = () => {
      if (!lm.isLocationAvailable) { fromBrowser(); return; }
      if (silent && lm.isAccessRequested && !lm.isAccessGranted) { finish(); return; } // refused before: do not nag
      lm.getLocation((loc) => {
        if (loc && loc.latitude != null) {
          accept(loc.latitude, loc.longitude, loc.horizontal_accuracy);
          // a rough answer from Telegram: try the WebView GPS for a sharper one
          if (loc.horizontal_accuracy && loc.horizontal_accuracy > GOOD_ACCURACY && navigator.geolocation) fromBrowser();
          else finish();
          return;
        }
        if (lm.isAccessRequested && !lm.isAccessGranted) {
          finish(silent ? null : "locDenied");
          if (!silent) { try { lm.openSettings(); } catch (_) { /* old client */ } }
        } else fromBrowser();
      });
    };
    // init() only calls back the first time; after that the manager is ready to use directly
    if (lm.isInited) fromTelegram(); else lm.init(fromTelegram);
  }

  // Update only the add/stepper blocks so search focus and scroll position stay put.
  function refreshActions(id) {
    const b = S.byId.get(id);
    if (S.view === "cart") { render(); return; }
    keepFocus(() => document.querySelectorAll(`[data-action="${id}"]`).forEach((el) => { el.innerHTML = actionHTML(b, el.dataset.v); }));
    syncChrome();
  }

  // --- checkout -------------------------------------------------------------------------

  function validate() {
    const f = S.form, e = {};
    if (f.full_name.trim().length < 2) e.full_name = t("errName");
    const digits = f.phone.replace(/[\s()\-]/g, "");
    if (!/^\+?\d{9,15}$/.test(digits)) e.phone = t("errPhone");
    if (f.delivery_type === "delivery" && f.lat == null && f.address.trim().length < 5) e.address = t("errAddress");
    if (f.delivery_type === "post" && f.post_address.trim().length < 5) e.post_address = t("errPost");
    S.errors = e;
    return !Object.keys(e).length;
  }

  async function submitOrder() {
    if (S.sending) return;
    if (!validate()) {
      haptic("error"); render();
      const bad = $app.querySelector("[aria-invalid]"); // the order button is far below the field
      bad.focus({ preventScroll: true }); bad.scrollIntoView({ block: "center" });
      return;
    }
    if (!inTelegram && S.me === false) { toast(t("openInTg")); return; }
    S.sending = true; syncChrome();
    const payload = Object.assign({}, S.form, { items: cartLines().map((l) => ({ book_id: l.book.id, quantity: l.qty })) });
    delete payload.lat; delete payload.lon; delete payload.acc; delete payload.post_address;
    if (S.form.delivery_type === "post") payload.address = S.form.post_address;
    if (S.form.delivery_type === "delivery" && S.form.lat != null) {
      payload.latitude = S.form.lat; payload.longitude = S.form.lon;
      // the street name from the map helps the courier when no details were typed
      if (!payload.address.trim() && S.geoLabel) payload.address = S.form.address = S.geoLabel;
    }
    try {
      const order = await api("/orders", { method: "POST", body: JSON.stringify(payload) });
      S.lastOrder = order; S.cart = {}; save(); saveForm(); S.form.note = "";
      loadMe(); // order list and saved addresses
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
      case "cart": openTab("cart"); break;
      case "orders": openTab("orders"); break;
      case "home": home(); break;
      case "back": back(); break;
      case "repay": el.disabled = true; repay().finally(() => { el.disabled = false; }); break;
      case "locate": locate(); break;
      case "addr": pickSaved(id); break;
      case "payorder": el.disabled = true; payOrder(id).finally(() => { el.disabled = false; }); break;
      case "cat":
        S.cat = id; haptic("light"); refreshGrid(); // the chip row is not redrawn, so it keeps its scroll position
        document.querySelectorAll(".chip").forEach((c) => { c.classList.toggle("active", c === el); c.setAttribute("aria-pressed", c === el); });
        el.scrollIntoView({ block: "nearest", inline: "center" });
        break;
      case "clearq": { S.q = ""; const q = document.getElementById("q"); q.value = ""; refreshGrid(); q.focus(); break; }
      case "showall": S.q = ""; S.cat = 0; render(); break;
      case "retryme": S.me = null; render(); loadMe(); break;
      case "reload": location.reload(); break;
      case "seg":
        S.form[el.dataset.name] = el.dataset.val;
        if (S.form.delivery_type === "post") S.form.payment_method = "card"; // no cash by post
        haptic("light"); saveForm();
        if (el.dataset.name === "delivery_type") { render(); break; }
        // payment: nothing else depends on it, and a full redraw would reload the map
        el.parentElement.querySelectorAll("button").forEach((b) => { b.classList.toggle("on", b === el); b.setAttribute("aria-pressed", b === el); });
        break;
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
      refreshGrid();
    } else if (el.dataset.f) {
      S.form[el.dataset.f] = el.value;
      if (el.dataset.f === "address") markSaved();
      if (S.errors[el.dataset.f]) clearError(el.dataset.f);
    }
  });
  $app.addEventListener("change", (ev) => { if (ev.target.dataset.f) saveForm(); });
  $app.addEventListener("keydown", (ev) => { if (ev.target.id === "q" && ev.key === "Enter") ev.target.blur(); });

  $fallback.addEventListener("click", onMain);
  $tabbar.addEventListener("click", (ev) => {
    const b = ev.target.closest("[data-tab]");
    if (b) openTab(b.dataset.tab);
  });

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
      if (!S.form.post_address) S.form.post_address = S.me.post_address || "";
      // address and point only together: text of one address with the pin of another would mislead the courier
      const blank = !S.form.address && S.form.lat == null;
      if (blank) S.form.address = S.me.address || "";
      if (blank && S.me.location) {
        S.form.lat = S.me.location[0]; S.form.lon = S.me.location[1]; S.form.acc = null;
        if (map && !map._userMoved && S.view === "checkout") { map.setView([S.form.lat, S.form.lon], 17); reverseGeocode(S.form.lat, S.form.lon); }
      }
      if (S.view === "orders" || (langChanged && S.shop && S.view !== "checkout")) render();
    } catch (err) {
      S.meStatus = err.status;
      if (!S.me) S.me = false; // a failed refresh keeps what was loaded before
      if (S.view === "orders") render();
    }
    maybeAutoLocate();
  }

  // Own palette, light or dark as Telegram is; Telegram's bars are painted to match, the top one always black.
  function applyTheme() {
    const dark = inTelegram ? tg.colorScheme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    if (!inTelegram) return;
    const css = getComputedStyle(document.documentElement), color = (name) => css.getPropertyValue(name).trim();
    for (const [set, name] of [["setHeaderColor", "--head"], ["setBackgroundColor", "--bg"], ["setBottomBarColor", "--bg"]]) {
      try { tg[set](color(name)); } catch (_) { /* old client */ }
    }
    try { tg.MainButton.setParams({ color: color("--brand"), text_color: color("--on-brand") }); } catch (_) { /* old client */ }
  }
  applyTheme();

  if (tg) {
    tg.ready();
    tg.expand();
    tg.onEvent("themeChanged", applyTheme);
    if (tg.MainButton) tg.MainButton.onClick(onMain);
    if (tg.BackButton) tg.BackButton.onClick(back);
    if (tg.enableClosingConfirmation && cartCount()) tg.enableClosingConfirmation();
  }
  document.documentElement.lang = S.lang;
  if (!inTelegram) document.body.classList.add("browser");

  loadMe();
  loadCatalog().catch(() => {
    $app.innerHTML = `<div class="empty"><div class="big">${ic("alert")}</div><b>${t("networkErr")}</b><button class="btn" data-act="reload">${t("retry")}</button></div>`;
  });
})();
