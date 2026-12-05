"""Words for the language editions (/es, /hi). The stories themselves are translated
by src/translate.py; these are the page's own labels. Adding a language is: a block
here, a system prompt in translate.LANGUAGES."""

UI = {
    "es": {
        "name": "Español",
        "title": "Peanutlife en español: las buenas noticias de hoy",
        "description": "Cada mañana, las buenas noticias del mundo: historias reales de cosas que mejoran, resumidas con IA a partir de los medios que las publicaron.",
        "h1": "El mundo mejoró un poquito hoy.",
        "h1_empty": "Las buenas noticias de hoy vienen en camino.",
        "how": "Así fue, en {n} buenas noticias →",
        "meta": "Edición global · {m} minutos para leerlas todas",
        "promise": "Sin cuentas, sin contraseñas, sin trucos. Vuelve mañana: aquí estaremos.",
        "why": "Por qué es buena noticia:",
        "why_h": "Por qué es buena noticia",
        "in_short": "En resumen",
        "share": "↗ Compartir",
        "share_lbl": "Comparte esta buena noticia",
        "share_msg": "Una buena noticia: ",
        "today": "Las buenas noticias de hoy",
        "min": "{n} min de lectura",
        "read_at": "Lee la historia completa en {src}",
        "opens": "Se abre en el sitio del medio, normalmente en inglés.",
        "ai": "Resumido y traducido con IA a partir de lo que publicó cada medio, sin revisión humana previa. Las fuentes originales suelen estar en inglés.",
        "ai_story": "Resumido y traducido con IA a partir de lo que publicó {src}, sin revisión humana previa.",
        "about": "Cómo hacemos cada día (en inglés)",
        "back": "← Todas las buenas noticias de hoy",
        "hint": "¿Prefieres leerlo en español? Peanutlife en español →",
        "sections": {"kids": "Niños", "politics": "Leyes y líderes", "nature": "Naturaleza", "sports": "Deportes",
                     "science": "Ciencia", "kindness": "Bondad", "culture": "Cultura", "progress": "Progreso",
                     "space": "Espacio", "health": "Salud", "animals": "Animales", "planet": "Planeta",
                     "schools": "Escuelas"},
        "fallback_section": "Hoy",
    },
    "hi": {
        "name": "हिंदी",
        "title": "Peanutlife हिंदी में: आज की अच्छी ख़बरें",
        "description": "हर सुबह दुनिया भर की अच्छी ख़बरें: चीज़ें सच में बेहतर हो रही हैं, उन्हें छापने वाले मीडिया की रिपोर्ट से AI द्वारा संक्षेप में।",
        "h1": "आज दुनिया थोड़ी और बेहतर हो गई।",
        "h1_empty": "आज की अच्छी ख़बरें रास्ते में हैं।",
        "how": "देखिए कैसे, {n} अच्छी ख़बरों में →",
        "meta": "वैश्विक संस्करण · सब पढ़ने में {m} मिनट",
        "promise": "न अकाउंट, न पासवर्ड, न कोई चालाकी। कल फिर आइए, हम यहीं मिलेंगे।",
        "why": "यह अच्छी ख़बर क्यों है:",
        "why_h": "यह अच्छी ख़बर क्यों है",
        "in_short": "संक्षेप में",
        "share": "↗ शेयर करें",
        "share_lbl": "यह अच्छी ख़बर शेयर करें",
        "share_msg": "एक अच्छी ख़बर: ",
        "today": "आज की अच्छी ख़बरें",
        "min": "{n} मिनट में पढ़ें",
        "read_at": "पूरी ख़बर {src} पर पढ़ें",
        "opens": "प्रकाशक की साइट पर खुलेगी, अक्सर अंग्रेज़ी में।",
        "ai": "हर मीडिया संस्थान की रिपोर्ट से AI द्वारा संक्षेप और अनुवाद, छपने से पहले किसी इंसान ने नहीं जाँचा। मूल स्रोत अक्सर अंग्रेज़ी में होते हैं।",
        "ai_story": "{src} की रिपोर्ट से AI द्वारा संक्षेप और अनुवाद, छपने से पहले किसी इंसान ने नहीं जाँचा।",
        "about": "हम हर दिन कैसे बनाते हैं (अंग्रेज़ी में)",
        "back": "← आज की सारी अच्छी ख़बरें",
        "hint": "हिंदी में पढ़ना चाहेंगे? Peanutlife हिंदी में →",
        "sections": {"kids": "बच्चे", "politics": "क़ानून और नेता", "nature": "प्रकृति", "sports": "खेल",
                     "science": "विज्ञान", "kindness": "दयालुता", "culture": "संस्कृति", "progress": "प्रगति",
                     "space": "अंतरिक्ष", "health": "सेहत", "animals": "जानवर", "planet": "धरती",
                     "schools": "स्कूल"},
        "fallback_section": "आज",
    },
}

LANGS = tuple(UI)


def browser_lang(accept_language: str | None) -> str | None:
    """A language edition matching the browser's first language, if we have one."""
    first = (accept_language or "").split(",")[0].strip()[:2].lower()
    return first if first in UI else None
