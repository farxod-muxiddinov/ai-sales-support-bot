"""User-facing texts in three languages: Uzbek, Russian, English."""

from __future__ import annotations

LANGUAGES: dict[str, str] = {
    "uz": "🇺🇿 O'zbekcha",
    "ru": "🇷🇺 Русский",
    "en": "🇬🇧 English",
}

DEFAULT_LANG = "en"

TEXTS: dict[str, dict[str, str]] = {
    "choose_language": {
        "uz": "Tilni tanlang:",
        "ru": "Выберите язык:",
        "en": "Choose your language:",
    },
    "welcome": {
        "uz": (
            "Assalomu alaykum, {name}! 👋\n\n"
            "Men <b>{company}</b> kompaniyasining AI yordamchisiman. Narxlar, xizmatlar, ish vaqti "
            "haqida istalgan savolingizni yozing yoki quyidagi tugmalardan foydalaning."
        ),
        "ru": (
            "Здравствуйте, {name}! 👋\n\n"
            "Я AI-ассистент <b>{company}</b>. Задайте любой вопрос о ценах, услугах "
            "и времени работы или воспользуйтесь кнопками ниже."
        ),
        "en": (
            "Hello, {name}! 👋\n\n"
            "I'm the AI assistant of <b>{company}</b>. Ask me anything about prices, services "
            "or opening hours, or use the buttons below."
        ),
    },
    "btn_book": {"uz": "📝 Qabulga yozilish", "ru": "📝 Записаться", "en": "📝 Book a visit"},
    "btn_services": {"uz": "💼 Xizmatlar va narxlar", "ru": "💼 Услуги и цены", "en": "💼 Services & prices"},
    "btn_contacts": {"uz": "📍 Manzil va aloqa", "ru": "📍 Адрес и контакты", "en": "📍 Address & contacts"},
    "btn_language": {"uz": "🌐 Til", "ru": "🌐 Язык", "en": "🌐 Language"},
    "btn_share_phone": {"uz": "📱 Raqamni yuborish", "ru": "📱 Отправить номер", "en": "📱 Share my number"},
    "btn_cancel": {"uz": "❌ Bekor qilish", "ru": "❌ Отмена", "en": "❌ Cancel"},
    "ask_services_prompt": {
        "uz": "Qanday xizmatlar bor va narxlari qancha?",
        "ru": "Какие у вас услуги и сколько они стоят?",
        "en": "What services do you offer and how much do they cost?",
    },
    "ask_contacts_prompt": {
        "uz": "Manzilingiz, ish vaqtingiz va telefon raqamingiz qanday?",
        "ru": "Какой у вас адрес, время работы и телефон?",
        "en": "What is your address, opening hours and phone number?",
    },
    "lead_ask_name": {
        "uz": "Ismingizni yozing:",
        "ru": "Как вас зовут?",
        "en": "What is your name?",
    },
    "lead_ask_phone": {
        "uz": "Telefon raqamingizni yuboring (tugmani bosing yoki +998901234567 ko'rinishida yozing):",
        "ru": "Отправьте номер телефона (нажмите кнопку или напишите в формате +998901234567):",
        "en": "Send your phone number (tap the button or type it like +998901234567):",
    },
    "lead_bad_phone": {
        "uz": "Raqam noto'g'ri ko'rinadi. Iltimos, qaytadan yuboring.",
        "ru": "Номер выглядит неверно. Пожалуйста, отправьте ещё раз.",
        "en": "That number doesn't look right. Please send it again.",
    },
    "lead_ask_service": {
        "uz": "Qaysi xizmat kerak va qachon kelmoqchisiz?",
        "ru": "Какая услуга нужна и когда вам удобно прийти?",
        "en": "Which service do you need, and when would you like to come?",
    },
    "lead_done": {
        "uz": "✅ Rahmat, {name}! Arizangiz qabul qilindi (№{lead_id}). Administrator tez orada siz bilan bog'lanadi.",
        "ru": "✅ Спасибо, {name}! Заявка принята (№{lead_id}). Администратор скоро свяжется с вами.",
        "en": "✅ Thank you, {name}! Your request is received (#{lead_id}). Our administrator will contact you soon.",
    },
    "cancelled": {
        "uz": "Bekor qilindi.",
        "ru": "Отменено.",
        "en": "Cancelled.",
    },
    "thinking": {
        "uz": "⏳ Javob tayyorlanmoqda...",
        "ru": "⏳ Готовлю ответ...",
        "en": "⏳ Preparing an answer...",
    },
    "ai_error": {
        "uz": "Kechirasiz, hozir javob bera olmadim. Birozdan keyin qayta urinib ko'ring yoki qabulga yoziling.",
        "ru": "Извините, сейчас не получилось ответить. Попробуйте чуть позже или оставьте заявку.",
        "en": "Sorry, I couldn't answer right now. Please try again shortly or book a visit.",
    },
    "too_fast": {
        "uz": "Biroz sekinroq, iltimos 🙂",
        "ru": "Чуть помедленнее, пожалуйста 🙂",
        "en": "A little slower, please 🙂",
    },
    "text_only": {
        "uz": "Hozircha faqat matnli xabarlarni tushunaman.",
        "ru": "Пока я понимаю только текстовые сообщения.",
        "en": "For now I only understand text messages.",
    },
}


def t(key: str, lang: str | None, **kwargs: object) -> str:
    """Return the text for `key` in `lang`, falling back to English."""
    variants = TEXTS[key]
    text = variants.get(lang or DEFAULT_LANG) or variants[DEFAULT_LANG]
    return text.format(**kwargs) if kwargs else text


def all_variants(key: str) -> set[str]:
    """Every language's version of a button label (used to match button presses)."""
    return set(TEXTS[key].values())
