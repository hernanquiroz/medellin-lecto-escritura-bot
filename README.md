# Medellín LEO — Bot de lectoescritura por WhatsApp

Bot de micro-retos de 5 minutos para niños de 6 a 12 años.
Combina fábulas cortas + preguntas de pensamiento crítico + medición de
fluidez (PPM proxy) y puntaje crítico, todo desde WhatsApp.

## Componentes
- `whatsapp_bot.py` — webhook de WhatsApp (Flask + Twilio Sandbox)
- `app.py` — panel de progreso en Streamlit
- `db.py` — SQLite local (`leo.db`)
- `content_loader.py` — carga fábulas y preguntas

## Ejecutar local
```bash
pip install -r requirements.txt
python init_db.py
python whatsapp_bot.py
streamlit run app.py
