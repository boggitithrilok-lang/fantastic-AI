import os
import uuid
from datetime import timedelta

from flask import Flask, jsonify, render_template, request, send_from_directory, session
from openai import OpenAI
from openai import APIConnectionError, APITimeoutError, AuthenticationError, OpenAIError, RateLimitError

from database import (
    create_chat,
    delete_chat,
    get_chats,
    get_messages,
    init_db,
    save_message,
)


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=None,
)
app.config.update(
    SECRET_KEY=os.getenv("SECRET_KEY", "development-only-change-this-secret"),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("VERCEL") == "1",
    PERMANENT_SESSION_LIFETIME=timedelta(days=30),
)

MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
OPENAI_TIMEOUT_SECONDS = 45
_db_ready = False


def ensure_database():
    """Initialize the hosted database once per warm serverless instance."""
    global _db_ready
    if _db_ready:
        return
    init_db()
    _db_ready = True


@app.before_request
def prepare_api_request():
    if request.path.startswith("/api/"):
        if os.getenv("VERCEL") == "1" and not os.getenv("SECRET_KEY"):
            return jsonify({"error": "Set SECRET_KEY in Vercel Environment Variables before using the app."}), 503
        try:
            ensure_database()
        except Exception:
            app.logger.exception("Database initialization failed")
            return jsonify({
                "error": "The database is not ready. Check the DATABASE_URL environment variable and database connection."
            }), 503

        if "owner_id" not in session:
            session["owner_id"] = str(uuid.uuid4())
        session.permanent = True


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/style.css")
def style_file():
    return send_from_directory(os.path.join(BASE_DIR, "public"), "style.css")


@app.get("/script.js")
def script_file():
    return send_from_directory(os.path.join(BASE_DIR, "public"), "script.js")


@app.get("/health")
def health():
    return jsonify({"ok": True, "app": "Thrilok AI"})


@app.get("/api/chats")
def chats():
    return jsonify(get_chats(session["owner_id"]))


@app.post("/api/chats")
def new_chat():
    chat_id = create_chat(session["owner_id"])
    return jsonify({"id": chat_id})


@app.get("/api/chats/<int:chat_id>/messages")
def messages(chat_id):
    return jsonify(get_messages(chat_id, session["owner_id"]))


@app.delete("/api/chats/<int:chat_id>")
def remove_chat(chat_id):
    delete_chat(chat_id, session["owner_id"])
    return jsonify({"ok": True})


@app.post("/api/chat")
def chat():
    if not os.getenv("OPENAI_API_KEY"):
        return jsonify({"error": "The AI service is not configured yet. Add OPENAI_API_KEY in Vercel Environment Variables."}), 503

    data = request.get_json(silent=True) or {}
    chat_id = data.get("chat_id")
    user_text = (data.get("message") or "").strip()

    if not isinstance(chat_id, int) or not user_text:
        return jsonify({"error": "A chat and a message are required."}), 400
    if len(user_text) > 4000:
        return jsonify({"error": "Please keep messages under 4,000 characters."}), 400

    owner_id = session["owner_id"]
    try:
        save_message(chat_id, owner_id, "user", user_text)
    except ValueError:
        return jsonify({"error": "That conversation was not found. Start a new chat."}), 404

    history = get_messages(chat_id, owner_id)
    prompt_messages = [
        {
            "role": "system",
            "content": "You are Thrilok AI, a helpful, friendly assistant. Be accurate, clear, and safe. If you are unsure, say so.",
        }
    ]
    prompt_messages.extend(
        {"role": item["role"], "content": item["content"]}
        for item in history[-20:]
    )

    try:
        client = OpenAI(timeout=OPENAI_TIMEOUT_SECONDS, max_retries=1)
        response = client.chat.completions.create(
            model=MODEL,
            messages=prompt_messages,
            max_completion_tokens=1200,
        )
        answer = (response.choices[0].message.content or "").strip()
        if not answer:
            answer = "I couldn't create a response just now. Please try again."
        save_message(chat_id, owner_id, "assistant", answer)
        return jsonify({"answer": answer})
    except AuthenticationError:
        app.logger.exception("AI provider authentication failed")
        return jsonify({"error": "The AI service key is invalid. Check OPENAI_API_KEY in Vercel."}), 503
    except RateLimitError:
        app.logger.exception("AI provider rate limit reached")
        return jsonify({"error": "The AI service is busy or its usage limit has been reached. Please try again later."}), 429
    except (APITimeoutError, TimeoutError):
        return jsonify({"error": "The AI took too long to respond. Please try again."}), 504
    except APIConnectionError:
        app.logger.exception("Could not connect to AI provider")
        return jsonify({"error": "Thrilok AI could not connect to its AI service. Please try again."}), 502
    except OpenAIError:
        app.logger.exception("AI provider returned an error")
        return jsonify({"error": "The AI service returned an error. Please try again later."}), 502
    except Exception:
        app.logger.exception("Unexpected chat error")
        return jsonify({"error": "Something went wrong while generating the reply."}), 500


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), debug=os.getenv("FLASK_DEBUG") == "1")
