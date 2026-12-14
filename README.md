# Medellín LEO — Bot de lectoescritura por WhatsApp

Bot de micro-retos de 5 minutos para niños de 6 a 12 años.
Combina fábulas cortas + preguntas de pensamiento crítico + medición de
fluidez (PPM proxy) y puntaje crítico, todo desde WhatsApp.

## Estructura del proyecto

| # | Archivo | Rol |
|---|---------|-----|
| 1 | `.gitignore` | Evita subir `leo.db` y `.env` |
| 2 | `LICENSE` | Licencia MIT |
| 3 | `README.md` | Este archivo |
| 4 | `requirements.txt` | Dependencias Python |
| 5 | `.env.example` | Variables de entorno (plantilla) |
| 6 | `Procfile` | Comando de arranque para Render/Fly |
| 7 | `init_db.py` | Crea `leo.db` |
| 8 | `db.py` | Capa SQLite (usuarios + interacciones) |
| 9 | `data/fabulas_es.json` | Fábulas de dominio público |
| 10 | `data/questions_es.json` | Preguntas críticas |
| 11 | `content_loader.py` | Carga fábulas/preguntas |
| 12 | `game_engine.py` | Rúbrica de puntaje + racha |
| 13 | `whatsapp_bot.py` | Webhook WhatsApp (Flask + Twilio) |
| 14 | `app.py` | Panel Streamlit |

## Ejecutar en local

```bash
pip install -r requirements.txt
cp .env.example .env      # opcional en local
python init_db.py
python whatsapp_bot.py    # puerto 5000
streamlit run app.py      # puerto 8501
