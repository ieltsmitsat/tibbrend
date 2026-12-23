"""Bot texts in Uzbek and Russian."""

TEXTS: dict[str, dict[str, str]] = {
    "choose_lang": {"uz": "Tilni tanlang / Выберите язык", "ru": "Tilni tanlang / Выберите язык"},
    "welcome": {
        "uz": "📚 <b>{shop}</b>\n<i>kitob do'koni</i>\n\n"
        "Assalomu alaykum, xush kelibsiz!\n\n"
        "Javondan kitob tanlang yoki menga shunchaki yozing: qaysi kitobni qidiryapsiz, qanday janr yoqadi? "
        "Mos kitobni topib beraman.",
        "ru": "📚 <b>{shop}</b>\n<i>книжный магазин</i>\n\n"
        "Здравствуйте! Добро пожаловать!\n\n"
        "Выберите книгу на полке или просто напишите мне, какую книгу ищете или какой жанр любите. "
        "Помогу подобрать.",
    },
    "open_shop": {"uz": "Barcha kitoblar muqovasi bilan shu yerda:", "ru": "Все книги с обложками здесь:"},
    "saved_addresses": {"uz": "Yoki oldingi manzillaringizdan birini tanlang:", "ru": "Или выберите один из прежних адресов:"},
    "map_point": {"uz": "Xaritadagi nuqta", "ru": "Точка на карте"},
    "btn_shop": {"uz": "🛍 Do'konni ochish", "ru": "🛍 Открыть магазин"},
    "btn_catalog": {"uz": "📚 Katalog", "ru": "📚 Каталог"},
    "btn_search": {"uz": "🔎 Qidirish", "ru": "🔎 Поиск"},
    "btn_cart": {"uz": "🛒 Savat", "ru": "🛒 Корзина"},
    "btn_orders": {"uz": "📦 Buyurtmalarim", "ru": "📦 Мои заказы"},
    "btn_contact": {"uz": "☎️ Aloqa", "ru": "☎️ Контакты"},
    "btn_lang": {"uz": "🌐 Til", "ru": "🌐 Язык"},
    "categories": {"uz": "📚 Qaysi javonga qaraymiz?", "ru": "📚 К какой полке подойдём?"},
    "all_books": {"uz": "📖 Barcha kitoblar", "ru": "📖 Все книги"},
    "no_books": {"uz": "Bu bo'limda hozircha kitob yo'q.", "ru": "В этом разделе пока нет книг."},
    "books_list": {"uz": "Kitobni tanlang:", "ru": "Выберите книгу:"},
    "search_prompt": {
        "uz": "Kitob nomi, muallif yoki mavzuni yozing:",
        "ru": "Напишите название, автора или тему:",
    },
    "search_empty": {
        "uz": "Afsuski, «{q}» bo'yicha kitob topilmadi. Boshqacha yozib ko'ring yoki menga savolingizni yozing.",
        "ru": "К сожалению, по запросу «{q}» ничего не найдено. Попробуйте иначе или просто задайте вопрос.",
    },
    "search_found": {"uz": "Topilgan kitoblar:", "ru": "Найденные книги:"},
    "add_cart": {"uz": "➕ Savatga", "ru": "➕ В корзину"},
    "buy_now": {"uz": "🛒 Sotib olish", "ru": "🛒 Купить"},
    "back": {"uz": "⬅️ Orqaga", "ru": "⬅️ Назад"},
    "added": {"uz": "Savatga qo'shildi ✅", "ru": "Добавлено в корзину ✅"},
    "out_of_stock": {"uz": "Afsuski, bu kitob hozir mavjud emas.", "ru": "К сожалению, этой книги сейчас нет."},
    "cart_empty": {"uz": "Savatingiz bo'sh. 📚 Katalogdan kitob tanlang.", "ru": "Корзина пуста. Выберите книгу в 📚 Каталоге."},
    "cart_title": {"uz": "🛒 Savatingiz:", "ru": "🛒 Ваша корзина:"},
    "checkout": {"uz": "✅ Buyurtma berish", "ru": "✅ Оформить заказ"},
    "clear_cart": {"uz": "🗑 Tozalash", "ru": "🗑 Очистить"},
    "ask_name": {"uz": "Ismingizni yozing:", "ru": "Напишите ваше имя:"},
    "ask_phone": {
        "uz": "Telefon raqamingizni yuboring (pastdagi tugma orqali yoki yozib):",
        "ru": "Отправьте номер телефона (кнопкой ниже или текстом):",
    },
    "btn_share_phone": {"uz": "📱 Raqamni yuborish", "ru": "📱 Отправить номер"},
    "reg_phone": {
        "uz": "Buyurtmalarni tez rasmiylashtirish uchun telefon raqamingizni bir marta yuboring "
        "(pastdagi tugma orqali yoki yozib). Keyin qayta so'ramaymiz.",
        "ru": "Отправьте номер телефона один раз (кнопкой ниже или текстом), чтобы быстро оформлять заказы. "
        "Больше спрашивать не будем.",
    },
    "phone_saved": {"uz": "✅ Raqamingiz saqlandi: {phone}", "ru": "✅ Номер сохранён: {phone}"},
    "bad_phone": {"uz": "Raqam noto'g'ri. Masalan: +998901234567", "ru": "Неверный номер. Например: +998901234567"},
    "ask_delivery": {"uz": "Qanday olasiz?", "ru": "Как получите заказ?"},
    "btn_delivery": {"uz": "🚚 Kuryer (Toshkent shahri)", "ru": "🚚 Курьер (город Ташкент)"},
    "btn_post": {"uz": "📮 Pochta (viloyatlarga)", "ru": "📮 Почта (в регионы)"},
    "btn_pickup": {"uz": "🏬 Olib ketish", "ru": "🏬 Самовывоз"},
    "ask_address": {
        "uz": "Toshkent shahridagi manzilni yozing (tuman, ko'cha, uy) yoki 📍 lokatsiya yuboring:",
        "ru": "Напишите адрес в Ташкенте (район, улица, дом) или отправьте 📍 локацию:",
    },
    "ask_post_address": {
        "uz": "BTS yoki UzPost orqali yuboramiz. Manzilni yozing: viloyat, shahar/tuman, ko'cha, uy:",
        "ru": "Отправим через BTS или UzPost. Напишите адрес: область, город/район, улица, дом:",
    },
    "post_card_only": {
        "uz": "Pochta orqali yuborishda faqat karta bilan to'lanadi.",
        "ru": "При отправке почтой оплата только картой.",
    },
    "only_tashkent": {
        "uz": "Kuryer faqat Toshkent shahri ichida yetkazadi. Boshqa joylarga pochtani tanlang.",
        "ru": "Курьер доставляет только по городу Ташкенту. В другие места выберите почту.",
    },
    "btn_location": {"uz": "📍 Lokatsiya yuborish", "ru": "📍 Отправить локацию"},
    "ask_payment": {"uz": "To'lov usulini tanlang:", "ru": "Выберите способ оплаты:"},
    "btn_card": {"uz": "💳 Karta orqali", "ru": "💳 Картой"},
    "btn_cash": {"uz": "💵 Naqd (qabul qilganda)", "ru": "💵 Наличными при получении"},
    "confirm_order": {"uz": "Buyurtmani tekshiring:\n\n{summary}\n\nTasdiqlaysizmi?", "ru": "Проверьте заказ:\n\n{summary}\n\nПодтверждаете?"},
    "btn_confirm": {"uz": "✅ Tasdiqlash", "ru": "✅ Подтвердить"},
    "btn_cancel": {"uz": "❌ Bekor qilish", "ru": "❌ Отменить"},
    "cancelled": {"uz": "Buyurtma bekor qilindi.", "ru": "Заказ отменён."},
    "order_created": {
        "uz": "Rahmat! Buyurtmangiz #{id} qabul qilindi 🎉\nTez orada siz bilan bog'lanamiz.",
        "ru": "Спасибо! Ваш заказ #{id} принят 🎉\nСкоро мы с вами свяжемся.",
    },
    "pay_card": {
        "uz": "💳 To'lov uchun karta:\n{card}\n{holder}\n\nSumma: {total}\n\nTo'lovdan so'ng chek rasmini (skrinshot) shu yerga yuboring.",
        "ru": "💳 Карта для оплаты:\n{card}\n{holder}\n\nСумма: {total}\n\nПосле оплаты отправьте сюда фото чека (скриншот).",
    },
    "pay_auto": {
        "uz": "💳 To'lov: aynan {amount} ni shu kartaga o'tkazing:\n\n{card}\n\n⏳ {minutes} daqiqa ichida o'tkazing. "
        "Pul tushishi bilan buyurtma o'zi tasdiqlanadi, chek yuborish shart emas.{diff}",
        "ru": "💳 Оплата: переведите ровно {amount} на эту карту:\n\n{card}\n\n⏳ В течение {minutes} минут. "
        "Как только деньги поступят, заказ подтвердится автоматически, чек отправлять не нужно.{diff}",
    },
    "pay_exact_note": {
        "uz": "\n\n⚠️ Summa buyurtmadan {extra} ko'p: to'lov aniqlanishi uchun aynan shu summani yuboring.",
        "ru": "\n\n⚠️ Сумма на {extra} больше заказа: отправьте ровно эту сумму, чтобы платёж определился.",
    },
    "pay_paid": {
        "uz": "✅ To'lov qabul qilindi! Buyurtma #{id} tasdiqlandi.",
        "ru": "✅ Оплата получена! Заказ #{id} подтверждён.",
    },
    "pay_expired": {
        "uz": "⌛ Buyurtma #{id} uchun to'lov vaqti tugadi. Hali to'lamagan bo'lsangiz, qayta to'lash tugmasini bosing.",
        "ru": "⌛ Время оплаты заказа #{id} истекло. Если вы ещё не оплатили, нажмите «Оплатить снова».",
    },
    "pay_expired_ig": {
        "uz": "⌛ Buyurtma #{id} uchun to'lov vaqti tugadi. Menejerimiz siz bilan bog'lanib, to'lovni qayta yuboradi.",
        "ru": "⌛ Время оплаты заказа #{id} истекло. Менеджер свяжется с вами и пришлёт оплату заново.",
    },
    "btn_repay": {"uz": "🔄 Qayta to'lash", "ru": "🔄 Оплатить снова"},
    "btn_pay_order": {"uz": "💳 #{id} ni to'lash", "ru": "💳 Оплатить #{id}"},
    "pay_unavailable": {
        "uz": "To'lovni yaratib bo'lmadi. Biroz kutib qayta urinib ko'ring yoki operatorga yozing.",
        "ru": "Не удалось создать платёж. Попробуйте позже или напишите оператору.",
    },
    "receipt_received": {
        "uz": "Chek qabul qilindi ✅ To'lovni tekshirib, buyurtmani tasdiqlaymiz.",
        "ru": "Чек получен ✅ Проверим оплату и подтвердим заказ.",
    },
    "send_receipt_photo": {"uz": "Iltimos, chekni rasm ko'rinishida yuboring.", "ru": "Пожалуйста, отправьте чек фотографией."},
    "no_orders": {"uz": "Sizda hali buyurtma yo'q.", "ru": "У вас пока нет заказов."},
    "contact": {
        "uz": "☎️ {phone}\n✈️ {tg}\n🕘 {hours}\n🏬 {pickup}",
        "ru": "☎️ {phone}\n✈️ {tg}\n🕘 {hours}\n🏬 {pickup}",
    },
    "status_changed": {"uz": "Buyurtma #{id} holati: {status}", "ru": "Статус заказа #{id}: {status}"},
    "stock_error": {
        "uz": "Afsuski, «{title}» yetarli miqdorda qolmadi. Savatni tekshiring.",
        "ru": "К сожалению, «{title}» нет в нужном количестве. Проверьте корзину.",
    },
    "typing_wait": {"uz": "…", "ru": "…"},
}


def t(key: str, lang: str = "uz", **kwargs: object) -> str:
    entry = TEXTS.get(key, {})
    text = entry.get(lang) or entry.get("uz") or key
    return text.format(**kwargs) if kwargs else text


def all_variants(key: str) -> set[str]:
    return set(TEXTS[key].values())
