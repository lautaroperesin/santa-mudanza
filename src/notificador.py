import os
import re
import requests
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

class Notificador:
    def __init__(self):
        self.token = os.getenv("TELEGRAM_TOKEN")
        self.chat_id = os.getenv("TELEGRAM_CHAT_ID")

    def enviar_mensaje(self, mensaje):
        """Envía un mensaje de texto simple a Telegram."""
        if not self.token or not self.chat_id:
            print("ERROR: Faltan configurar el TOKEN o CHAT_ID en el .env")
            return

        url = f"https://api.telegram.org/bot{self.token}/sendMessage"
        data = {
            "chat_id": self.chat_id,
            "text": mensaje,
            "parse_mode": "Markdown"
        }

        try:
            response = requests.post(url, data=data)
            if response.status_code != 200:
                print(f"Error enviando a Telegram: {response.text}")
        except Exception as e:
            print(f"Excepción al enviar telegram: {e}")

    def formatear_y_enviar(self, propiedad):
        """Recibe un aviso (normalizado) y lo manda en formato Markdown."""
        def limpio(texto, largo=None):
            texto = ' '.join(str(texto or '').split())
            if largo and len(texto) > largo:
                texto = texto[:largo].rsplit(' ', 1)[0] + '…'
            # caracteres que rompen el Markdown de Telegram (el mensaje se rechazaría)
            return re.sub(r'([_*`\[])', r'\\\1', texto)

        detalles = ' · '.join(filter(None, [
            (propiedad.get('tipo') or '').capitalize() or None,
            f"{propiedad['dormitorios']} dorm." if propiedad.get('dormitorios') is not None else None,
            propiedad.get('barrio'),
        ]))
        texto = (
            f"🏠 *NUEVO AVISO*\n\n"
            f"💰 *Precio:* {limpio(propiedad.get('precio'))}\n"
            f"📍 *Título:* {limpio(propiedad.get('titulo'), 120)}\n"
            + (f"🛏️ {limpio(detalles)}\n" if detalles else '')
            + f"🗒️ *Descripción:* {limpio(propiedad.get('descripcion'), 300)}\n"
            f"🔗 [Ver en {limpio(propiedad.get('portal'))}]({propiedad.get('link')})"
        )
        self.enviar_mensaje(texto)
