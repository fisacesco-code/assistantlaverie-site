import json
import mimetypes
import os
import smtplib
from email.message import EmailMessage
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent
ENV_PATH = ROOT_DIR / ".env"


def load_dotenv():
    if not ENV_PATH.exists():
        return

    for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue

        key, value = stripped.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_dotenv()

HOST = os.environ.get("VOICEWASH_HOST", "127.0.0.1")
PORT = int(os.environ.get("VOICEWASH_PORT", "4174"))
SMTP_HOST = os.environ.get("VOICEWASH_SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.environ.get("VOICEWASH_SMTP_PORT", "587"))
SMTP_USER = os.environ.get("VOICEWASH_SMTP_USER", "")
SMTP_PASS = os.environ.get("VOICEWASH_SMTP_PASS", "")
CONTACT_TO = os.environ.get("VOICEWASH_CONTACT_TO", "fisacesco@gmail.com")


class VoiceWashHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT_DIR), **kwargs)

    def do_POST(self):
        if self.path != "/api/contact":
            self._send_json(
                HTTPStatus.NOT_FOUND,
                {"error": "Route introuvable."},
            )
            return

        content_length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(content_length)

        try:
            payload = json.loads(raw_body.decode("utf-8"))
        except json.JSONDecodeError:
            self._send_json(
                HTTPStatus.BAD_REQUEST,
                {"error": "Requete invalide."},
            )
            return

        name = payload.get("name", "").strip()
        email = payload.get("email", "").strip()
        sites = payload.get("sites", "").strip()
        message = payload.get("message", "").strip()

        if not name or not email or not message:
            self._send_json(
                HTTPStatus.BAD_REQUEST,
                {"error": "Merci de remplir le nom, l'e-mail et le message."},
            )
            return

        if not SMTP_USER or not SMTP_PASS:
            self._send_json(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                {
                    "error": (
                        "Le serveur mail n'est pas configure. "
                        "Ajoutez VOICEWASH_SMTP_USER et VOICEWASH_SMTP_PASS."
                    )
                },
            )
            return

        try:
            self._send_contact_email(name, email, sites, message)
        except Exception:
            self._send_json(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                {"error": "Impossible d'envoyer l'e-mail pour le moment."},
            )
            return

        self._send_json(
            HTTPStatus.OK,
            {"ok": True},
        )

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def guess_type(self, path):
        guessed_type, _ = mimetypes.guess_type(path)
        return guessed_type or "application/octet-stream"

    def _send_contact_email(self, name, email, sites, message):
        mail = EmailMessage()
        mail["Subject"] = "Demande de contact VoiceWash"
        mail["From"] = SMTP_USER
        mail["To"] = CONTACT_TO
        mail["Reply-To"] = email
        mail.set_content(
            "\n".join(
                [
                    "Nouvelle demande depuis le site VoiceWash",
                    "",
                    f"Nom : {name}",
                    f"E-mail : {email}",
                    f"Nombre de laveries : {sites or '(non renseigne)'}",
                    "",
                    "Probleme le plus frequent :",
                    message,
                ]
            )
        )

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=20) as smtp:
            smtp.starttls()
            smtp.login(SMTP_USER, SMTP_PASS)
            smtp.send_message(mail)

    def _send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def run():
    server = ThreadingHTTPServer((HOST, PORT), VoiceWashHandler)
    print(f"VoiceWash en ligne sur http://{HOST}:{PORT}")
    server.serve_forever()


if __name__ == "__main__":
    run()
