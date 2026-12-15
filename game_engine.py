"""Rúbrica de puntaje de pensamiento crítico (0–5) + bonus de racha."""

KEYWORDS_BY_LEVEL = {
    1: {
        "retell": ["porque", "entonces", "el personaje", "moraleja", "cuento", "historia"],
        "infer":  ["creo que", "tal vez", "parece que", "pienso que"],
    },
    2: {
        "retell": ["primero", "después", "al final", "el problema", "la moraleja"],
        "infer":  ["esto muestra", "la razón es", "se puede concluir", "por eso"],
    },
    3: {
        "retell": ["el conflicto", "la decisión", "la consecuencia", "la historia"],
        "infer":  ["sin embargo", "por otro lado", "esto implica", "en cambio"],
    },
}


def score_critical_response(text, question_id, level):
    t = text.lower().strip()
    score = 0
    reasons = []

    kw = KEYWORDS_BY_LEVEL.get(level, KEYWORDS_BY_LEVEL[1])

    if any(k in t for k in kw["retell"]):
        score += 2
        reasons.append("✅ Usaste información del cuento")
    if any(k in t for k in kw["infer"]):
        score += 2
        reasons.append("✅ Diste una razón o inferencia")
    if len(t.split()) >= 6 + level * 2:
        score += 1
        reasons.append("✅ Tu respuesta fue elaborada")

    if score == 0:
        return 0, "💪 Intenta responder con tus propias palabras y di por qué piensas así."
    return min(score, 5), " ".join(reasons)


def compute_streak_bonus(streak):
    return 2 if streak > 0 and streak % 3 == 0 else 0


def upgrade_level_if_ready(user):
    if user["streak"] >= 6 * user["level"] and user["level"] < 3:
        return user["level"] + 1
    return user["level"]
