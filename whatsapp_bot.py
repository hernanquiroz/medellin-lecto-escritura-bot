"""Webhook de WhatsApp. Flask + Twilio Sandbox (gratis para pilotos)."""
import os
import time
from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse

from db_turso import init_db, get_user, update_user, log_interaction
from content_loader import get_next_passage, get_critical_question
from game_engine import (
    compute_streak_bonus, score_critical_response, upgrade_level_if_ready,
)

app = Flask(__name__)
init_db()


def _start_new_passage(user, from_number, prefix=""):
    passage = get_next_passage(user["level"])
    user["current_passage_id"] = passage["id"]
    user["state"] = "reading"
    user["passage_start_ts"] = int(time.time())
    user["passage_word_count"] = len(passage["text"].split())
    update_user(user)
    log_interaction(from_number, "start", passage["id"])
    return (
        f"{prefix}📖 Reto de 5 minutos\n\n"
        f"{passage['text']}\n\n"
        "Cuando termines, responde LISTO."
    )


@app.route("/whatsapp", methods=["POST"])
def whatsapp():
    from_number = request.form.get("From", "").replace("whatsapp:", "")
    body = request.form.get("Body", "").strip().lower()

    user = get_user(from_number)
    resp = MessagingResponse()
    msg = resp.message()

    # 1) Inicio
    if body in ("hola", "iniciar", "start", ""):
        msg.body(_start_new_passage(user, from_number))
        return str(resp)

    # 2) Terminó de leer -> calcular PPM proxy + enviar pregunta
    if body == "listo" and user["state"] == "reading":
        elapsed = max(1, int(time.time()) - user.get("passage_start_ts", 0))
        words = user.get("passage_word_count", 0)
        ppm = (words / (elapsed / 60.0)) if elapsed and words else 0.0
        log_interaction(from_number, "read_done",
                        user["current_passage_id"], 0, ppm)

        q = get_critical_question(user["current_passage_id"])
        user["state"] = "answering"
        user["current_question_id"] = q["id"]
        update_user(user)

        msg.body(
            f"🧠 Pregunta de pensamiento crítico\n\n{q['question']}\n\n"
            "Responde con tus palabras. No hay una única respuesta correcta."
        )
        return str(resp)

    # 3) Respondió la pregunta -> evaluar + puntos + siguiente
    if user["state"] == "answering":
        score, feedback = score_critical_response(
            body, user["current_question_id"], user["level"]
        )
        bonus = compute_streak_bonus(user["streak"])
        user["points"] += score + bonus
        user["streak"] += 1
        user["level"] = upgrade_level_if_ready(user)
        user["state"] = "idle"
        update_user(user)
        log_interaction(from_number, "answer",
                        user["current_question_id"], score, 0)

        msg.body(
            f"{feedback}\n\n"
            f"⭐ Puntos: +{score} (racha +{bonus})\n"
            f"🏆 Total: {user['points']}  |  🪜 Nivel: {user['level']}\n\n"
            "Escribe OTRO para tu siguiente reto."
        )
        return str(resp)

    # 4) Atajo para siguiente reto
    if body == "otro":
        msg.body(_start_new_passage(user, from_number))
        return str(resp)

    msg.body("Escribe HOLA para empezar tu reto de 5 minutos.")
    return str(resp)


if __name__ == "__main__":
    app.run(port=int(os.environ.get("PORT", 5000)), debug=True)
