"""Carga fábulas y preguntas desde JSON local."""
import json
import os
import random

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
_passages = None
_questions = None


def _load():
    global _passages, _questions
    if _passages is None:
        with open(os.path.join(DATA_DIR, "fabulas_es.json"),
                  "r", encoding="utf-8") as f:
            _passages = json.load(f)
    if _questions is None:
        with open(os.path.join(DATA_DIR, "questions_es.json"),
                  "r", encoding="utf-8") as f:
            _questions = json.load(f)


def get_next_passage(level):
    """Devuelve una fábula del nivel. Aleatoria para variar."""
    _load()
    pool = [p for p in _passages if p["level"] == level]
    if not pool:
        pool = _passages
    return random.choice(pool)


def get_passage_by_id(pid):
    _load()
    for p in _passages:
        if p["id"] == pid:
            return p
    return None


def get_critical_question(passage_id):
    _load()
    for q in _questions:
        if q["passage_id"] == passage_id:
            return q
    return {"id": "fallback",
            "question": "¿De qué trata el cuento? Explícalo con tus palabras."}
