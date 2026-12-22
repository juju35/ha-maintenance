"""The few texts the tracker writes into its reminders, in Home Assistant's language."""

from __future__ import annotations

from homeassistant.core import HomeAssistant

# key: title (the reminder's title), overdue / soon (an item's status in the reminder), warranty (one ending soon).
TEXTS: dict[str, dict[str, str]] = {
    "en": {
        "title": "Maintenance · {n} to do",
        "overdue": "overdue",
        "soon": "soon",
        "warranty": "warranty until {day}",
    },
    "fr": {
        "title": "Entretien · {n} à faire",
        "overdue": "en retard",
        "soon": "bientôt",
        "warranty": "garantie jusqu’au {day}",
    },
    "de": {
        "title": "Wartung · {n} zu erledigen",
        "overdue": "überfällig",
        "soon": "bald",
        "warranty": "Garantie bis {day}",
    },
    "es": {
        "title": "Mantenimiento · {n} pendientes",
        "overdue": "atrasado",
        "soon": "pronto",
        "warranty": "garantía hasta el {day}",
    },
    "it": {
        "title": "Manutenzione · {n} da fare",
        "overdue": "in ritardo",
        "soon": "a breve",
        "warranty": "garanzia fino al {day}",
    },
    "nl": {
        "title": "Onderhoud · {n} te doen",
        "overdue": "te laat",
        "soon": "binnenkort",
        "warranty": "garantie tot {day}",
    },
    "pt": {
        "title": "Manutenção · {n} por fazer",
        "overdue": "em atraso",
        "soon": "em breve",
        "warranty": "garantia até {day}",
    },
    "pl": {
        "title": "Konserwacja · {n} do zrobienia",
        "overdue": "zaległe",
        "soon": "wkrótce",
        "warranty": "gwarancja do {day}",
    },
    "sr": {
        "title": "Одржавање · {n} за урадити",
        "overdue": "касни",
        "soon": "ускоро",
        "warranty": "гаранција до {day}",
    },
    "sr-Latn": {
        "title": "Održavanje · {n} za uraditi",
        "overdue": "kasni",
        "soon": "uskoro",
        "warranty": "garancija do {day}",
    },
    "ro": {
        "title": "Întreținere · {n} de făcut",
        "overdue": "întârziat",
        "soon": "în curând",
        "warranty": "garanție până la {day}",
    },
    "da": {
        "title": "Vedligeholdelse · {n} at gøre",
        "overdue": "forsinket",
        "soon": "snart",
        "warranty": "garanti til {day}",
    },
    "sv": {
        "title": "Underhåll · {n} att göra",
        "overdue": "försenat",
        "soon": "snart",
        "warranty": "garanti till {day}",
    },
    "bg": {
        "title": "Поддръжка · {n} за правене",
        "overdue": "просрочено",
        "soon": "скоро",
        "warranty": "гаранция до {day}",
    },
    "ru": {
        "title": "Обслуживание · {n} к выполнению",
        "overdue": "просрочено",
        "soon": "скоро",
        "warranty": "гарантия до {day}",
    },
    "uk": {
        "title": "Обслуговування · {n} до виконання",
        "overdue": "прострочено",
        "soon": "незабаром",
        "warranty": "гарантія до {day}",
    },
    "hu": {
        "title": "Karbantartás · {n} teendő",
        "overdue": "késésben",
        "soon": "hamarosan",
        "warranty": "garancia eddig: {day}",
    },
    "sk": {
        "title": "Údržba · {n} na vykonanie",
        "overdue": "po termíne",
        "soon": "čoskoro",
        "warranty": "záruka do {day}",
    },
    "cs": {"title": "Údržba · {n} k provedení", "overdue": "po termínu", "soon": "brzy", "warranty": "záruka do {day}"},
    "sl": {
        "title": "Vzdrževanje · {n} za opraviti",
        "overdue": "zamuja",
        "soon": "kmalu",
        "warranty": "garancija do {day}",
    },
    "lv": {"title": "Apkope · {n} jāpaveic", "overdue": "nokavēts", "soon": "drīz", "warranty": "garantija līdz {day}"},
    "el": {
        "title": "Συντήρηση · {n} εκκρεμότητες",
        "overdue": "εκπρόθεσμο",
        "soon": "σύντομα",
        "warranty": "εγγύηση έως {day}",
    },
}


def text(hass: HomeAssistant, key: str, **values: object) -> str:
    """The text in Home Assistant's language (its exact code, then its base language, then English)."""
    language = str(hass.config.language or "en")
    table = TEXTS.get(language) or TEXTS.get(language.split("-")[0]) or TEXTS["en"]
    template = table.get(key, TEXTS["en"][key])
    for name, value in values.items():
        template = template.replace("{" + name + "}", str(value))
    return template
