import html
from datetime import datetime

import gradio as gr

from components.icons import icon
from config.settings import APP_NAME, DISCLAIMER


# =====================================================================
# CHAT RENDERING
# Messages are kept as plain dicts and rendered to HTML so that the chat
# can match the reference design exactly (avatars, time stamps, ticks).
# =====================================================================

BOT_REPLY = (
    "Your question has been received, but the legal AI backend could not "
    "process it right now. Please try sending the message again."
)

USER_AVATAR = (
    '<svg width="36" height="36" viewBox="0 0 24 24" aria-hidden="true">'
    '<circle cx="12" cy="8.6" r="4.3"/>'
    '<path d="M3.4 23c0-4.9 3.9-8.3 8.6-8.3s8.6 3.4 8.6 8.3z"/></svg>'
)

QUICK_TOPICS = {
    "concepts": "Explain the key legal concepts every citizen should know under Indian law.",
    "cases": "Show me landmark case laws from the Supreme Court of India.",
    "procedures": "Explain the legal procedure for filing a case in an Indian court.",
    "faqs": "What are some frequently asked legal questions in India?",
}


def _now():
    return datetime.now().strftime("%I:%M %p")


def initial_history():
    return [{
        "role": "bot",
        "text": f"Hello! \U0001F44B\nI'm {APP_NAME}, your Law Assistant.\nHow can I help you today?",
        "time": _now(),
    }]


def render_chat(messages):

    parts = [
        '<div class="chat-scroll" role="log" aria-live="polite">',
        '<div class="day-divider"><span>Today</span></div>',
    ]

    for msg in messages or []:

        text = html.escape(msg["text"]).replace("\n", "<br>")
        stamp = html.escape(msg["time"])

        if msg["role"] == "bot":
            parts.append(f"""
            <div class="msg-row bot">
                <span class="avatar bot">{icon("scales", 26, 1.6)}</span>
                <div class="msg-col">
                    <div class="bubble bot">{text}</div>
                    <div class="stamp">{stamp}</div>
                </div>
            </div>""")
        else:
            parts.append(f"""
            <div class="msg-row user">
                <div class="msg-col">
                    <div class="bubble user">{text}</div>
                    <div class="stamp">{stamp}
                        <span class="ticks">{icon("ticks", 18, 2)}</span>
                    </div>
                </div>
                <span class="avatar user">{USER_AVATAR}</span>
            </div>""")

    parts.append("</div>")
    return "".join(parts)


SCROLL_JS = """
() => {
    const el = document.querySelector('.chat-scroll');
    if (el) { el.scrollTop = el.scrollHeight; }
}
"""


def create_chatbot_page():

    with gr.Column(
        visible=False,
        elem_classes=["content-panel", "chatbot-page"]
    ) as page:

        history = gr.State(initial_history)

        # CHAT WINDOW
        chat_view = gr.HTML(lambda: render_chat(initial_history()))

        # QUICK TOPICS
        with gr.Row(elem_classes=["suggestion-row"]):

            topic_buttons = {
                "concepts": gr.Button(
                    "Legal Concepts",
                    elem_classes=["chip", "suggestion-button", "chip-concepts"]),
                "cases": gr.Button(
                    "Case Laws",
                    elem_classes=["chip", "suggestion-button", "chip-cases"]),
                "procedures": gr.Button(
                    "Legal Procedures",
                    elem_classes=["chip", "suggestion-button", "chip-procedures"]),
                "faqs": gr.Button(
                    "FAQs",
                    elem_classes=["chip", "suggestion-button", "chip-faqs"]),
            }

        # INPUT BAR
        with gr.Row(elem_classes=["chat-input-row"]):

            attach_btn = gr.UploadButton(
                "Attach",
                file_types=[".pdf"],
                file_count="single",
                elem_classes=["attach-btn"]
            )

            message_input = gr.Textbox(
                placeholder="Type your query...",
                show_label=False,
                container=False,
                lines=1,
                max_lines=6,
                scale=1,
                elem_classes=["legal-chat-input"]
            )

            send_btn = gr.Button(
                "Send",
                elem_classes=["chat-send-button"]
            )

        # CONTROLS + DISCLAIMER
        with gr.Row(elem_classes=["chat-controls"]):

            clear_btn = gr.Button(
                "Clear Conversation",
                size="sm",
                elem_classes=["chat-clear-button"]
            )

            gr.Markdown(
                "● AI backend connected",
                elem_classes=["connection-status"]
            )

        gr.HTML(f'<div class="chat-disclaimer">{DISCLAIMER}</div>')

    # -----------------------------------------------------------------
    # EVENTS
    # -----------------------------------------------------------------

    def send_message(message, messages):

        messages = list(messages or initial_history())

        if not message or not message.strip():
            return "", messages, render_chat(messages)

        # Step 1 — show the user bubble and a typing indicator immediately,
        # so the chat feels responsive while the backend works.
        messages.append({"role": "user", "text": message.strip(), "time": _now()})
        messages.append({"role": "bot", "text": "● Typing…", "time": _now()})

        return "", messages, render_chat(messages)

    def _last_user_question(messages):
        for msg in reversed(messages or []):
            if msg.get("role") == "user":
                return msg.get("text", "")
        return ""

    def _format_reply(result):
        reply = result.get("answer") or (
            "I could not generate an answer for that question. "
            "Please try rephrasing it."
        )
        refs = result.get("results") or []
        if refs:
            cite = "\n".join(
                f"• {r.get('case_number') or r.get('doc_id', 'Judgment')} — "
                f"{r.get('court_name', '')} ({r.get('judgment_date', '')})"
                for r in refs[:3]
            )
            reply = f"{reply}\n\nReferences:\n{cite}"
        return reply

    def finish_reply(messages):

        from modules.rag_service import answer_question

        messages = list(messages or [])

        # Drop the typing indicator bubble before adding the real reply.
        if messages and messages[-1].get("role") == "bot" \
                and str(messages[-1].get("text", "")).startswith("● Typing"):
            messages = messages[:-1]

        question = _last_user_question(messages)

        if not question:
            return messages, render_chat(messages)

        try:
            reply = _format_reply(answer_question(question))
        except Exception as exc:
            reply = f"AI backend error: {exc}"

        messages.append({"role": "bot", "text": reply, "time": _now()})

        return messages, render_chat(messages)

    def receive_file(file, messages):

        from modules.rag_service import summarize_document

        messages = list(messages or initial_history())

        if not file:
            return messages, render_chat(messages)

        path = file[0] if isinstance(file, (list, tuple)) else file
        name = getattr(path, "name", str(path)).replace("\\", "/").split("/")[-1]

        messages.append({"role": "user", "text": f"Attached: {name}", "time": _now()})

        try:
            summary = summarize_document(path)
        except Exception:
            summary = (
                "Thank you, the judgment document was received, but its "
                "analysis could not be completed. Make sure the file is a "
                "text-based PDF."
            )

        messages.append({"role": "bot", "text": summary, "time": _now()})

        return messages, render_chat(messages)

    def clear_chat():
        messages = initial_history()
        return "", messages, render_chat(messages)

    gr.on(
        triggers=[send_btn.click, message_input.submit],
        fn=send_message,
        inputs=[message_input, history],
        outputs=[message_input, history, chat_view],
        show_progress="hidden"
    ).then(
        fn=finish_reply,
        inputs=[history],
        outputs=[history, chat_view],
        show_progress="hidden"
    ).then(fn=None, js=SCROLL_JS)

    attach_btn.upload(
        fn=receive_file,
        inputs=[attach_btn, history],
        outputs=[history, chat_view],
        show_progress="hidden"
    ).then(fn=None, js=SCROLL_JS)

    clear_btn.click(
        fn=clear_chat,
        inputs=None,
        outputs=[message_input, history, chat_view],
        show_progress="hidden"
    )

    for key, button in topic_buttons.items():
        button.click(
            fn=lambda prompt=QUICK_TOPICS[key]: prompt,
            inputs=None,
            outputs=message_input
        )

    return page
