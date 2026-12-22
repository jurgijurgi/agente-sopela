import json
import os
import smtplib
from email.message import EmailMessage
from duckduckgo_search import DDGS
from google import genai

# --- CONFIGURACIÓN DESDE GITHUB SECRETS ---
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
TU_EMAIL = os.environ["TU_EMAIL"]
PASSWORD_APLICACION_GMAIL = os.environ["PASSWORD_APLICACION_GMAIL"]
ARCHIVO_HISTORIAL = "tuits_vistos.json"

client = genai.Client(api_key=GEMINI_API_KEY)


def cargar_historial():
  if os.path.exists(ARCHIVO_HISTORIAL):
    with open(ARCHIVO_HISTORIAL, "r") as f:
      return set(json.load(f))
  return set()


def guardar_historial(vistos):
  with open(ARCHIVO_HISTORIAL, "w") as f:
    json.dump(list(vistos), f, indent=2)


def buscar_tuits():
  query = 'site:x.com "Sopelana" -Sopela'
  resultados = []
  with DDGS() as ddgs:
    for r in ddgs.text(query, timelimit="w", max_results=10):
      if "/status/" in r["href"]:
        resultados.append({
            "url": r["href"],
            "texto": r["body"],
        })
  return resultados


def es_sobre_el_pueblo(texto):
  prompt = f"""
    Analiza el siguiente fragmento de un tuit: "{texto}"
    ¿Se está refiriendo al municipio vizcaíno de Sopela (playas, metro, pueblo, noticias locales) usando el nombre antiguo "Sopelana"?
    Descarta si es un apellido, nombre de usuario o calle.
    Responde únicamente con la palabra SI o NO.
    """
  respuesta = client.models.generate_content(
      model="gemini-2.5-flash", contents=prompt
  )
  return "SI" in respuesta.text.strip().upper()


def enviar_correo(url, texto):
  msg = EmailMessage()
  msg["Subject"] = "📍 Nuevo tuit mencionando 'Sopelana'"
  msg["From"] = TU_EMAIL
  msg["To"] = TU_EMAIL

  cuerpo = f"""Se ha detectado una posible referencia al pueblo usando 'Sopelana':

Texto: "{texto}"

Enlace directo para responder:
{url}
"""
  msg.set_content(cuerpo)

  servidor = "smtp." + "gmail.com"
  with smtplib.SMTP_SSL(servidor, 465) as smtp:
    smtp.login(TU_EMAIL, PASSWORD_APLICACION_GMAIL)
    smtp.send_message(msg)


def ejecutar_agente():
  vistos = cargar_historial()
  tuits = buscar_tuits()
  nuevos_encontrados = 0

  for tuit in tuits:
    url = tuit["url"]
    if url in vistos:
      continue

    vistos.add(url)
    if es_sobre_el_pueblo(tuit["texto"]):
      enviar_correo(url, tuit["texto"])
      nuevos_encontrados += 1
      print(f"Enviado: {url}")

  guardar_historial(vistos)
  print(f"Revisión completada. {nuevos_encontrados} correos enviados.")


if __name__ == "__main__":
  ejecutar_agente()
