import os
import logging

import requests
from markupsafe import Markup, escape

from odoo import api, fields, models, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

CLAUDE_URL = "https://api.anthropic.com/v1/messages"
CLAUDE_DEFAULT_MODEL = "claude-sonnet-5-5"
OLLAMA_DEFAULT_URL = "http://ollama:11434"
OLLAMA_DEFAULT_MODEL = "qwen2.5:1.5b"
DEFAULT_SYSTEM = (
    "أنت مساعد ذكي داخل نظام Odoo. "
    "اكتب دائمًا بنفس لغة المستخدم. "
    "إذا كتب المستخدم بالعربية (حتى باللهجة المصرية) فرد بالعربية البسيطة فقط، "
    "ولا تستخدم أي كلمة بلغة أخرى (لا إنجليزية ولا إسبانية ولا صينية) "
    "إلا أسماء المنتجات مثل Odoo. "
    "If the user writes in English, reply in English only. "
    "كن واضحًا ومختصرًا، ولا تخترع معلومات، وإذا لم تكن متأكدًا فقل ذلك."
)


class AiChatbotConversation(models.Model):
    _name = "ai.chatbot.conversation"
    _description = "AI Chatbot Conversation"
    _order = "id desc"

    name = fields.Char(required=True, default=lambda self: _("New conversation"))
    user_id = fields.Many2one("res.users", default=lambda self: self.env.user, readonly=True)
    message_ids = fields.One2many("ai.chatbot.message", "conversation_id", string="Messages")
    user_input = fields.Text(string="Your message")
    chat_html = fields.Html(compute="_compute_chat_html", sanitize=False)

    @api.depends("message_ids.content")
    def _compute_chat_html(self):
        for rec in self:
            parts = []
            for m in rec.message_ids.sorted("id"):
                is_user = m.role == "user"
                who = _("You") if is_user else _("Bot")
                color = "#e8f0fe" if is_user else "#f1f3f4"
                # كل سطر بياخد اتجاهه لوحده (عربي يمين / إنجليزي شمال)
                lines = []
                for line in (m.content or "").split("\n"):
                    if line.strip():
                        lines.append(
                            Markup('<div dir="auto" style="text-align:start">%s</div>') % escape(line)
                        )
                    else:
                        lines.append(Markup("<div><br/></div>"))
                body = Markup("").join(lines)
                parts.append(
                    Markup(
                        '<div style="background:%s;padding:8px 12px;'
                        'border-radius:8px;margin:6px 0">'
                        '<div dir="auto" style="font-weight:bold;text-align:start">%s</div>%s</div>'
                    ) % (color, who, body)
                )
            rec.chat_html = Markup("").join(parts)

    # ---------- providers ----------
    def _call_ollama(self, icp, system, history):
        base = (icp.get_param("ai_chatbot.ollama_url") or OLLAMA_DEFAULT_URL).rstrip("/")
        model = icp.get_param("ai_chatbot.model") or OLLAMA_DEFAULT_MODEL
        payload = {
            "model": model,
            "stream": False,
            "options": {"temperature": 0.3},
            "messages": [{"role": "system", "content": system}] + history,
        }
        try:
            # أول رد ممكن ياخد وقت لأن الموديل بيتحمّل في الذاكرة
            resp = requests.post(base + "/api/chat", json=payload, timeout=600)
            resp.raise_for_status()
            return (resp.json().get("message") or {}).get("content", "")
        except requests.RequestException as e:
            detail = getattr(getattr(e, "response", None), "text", "") or str(e)
            raise UserError(_(
                "Ollama error: %s\n\nMake sure the model is downloaded: "
                "docker compose exec ollama ollama pull %s"
            ) % (detail, model))

    def _call_claude(self, icp, system, history):
        api_key = icp.get_param("ai_chatbot.api_key") or os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise UserError(_("Claude API key is missing (ai_chatbot.api_key)."))
        model = icp.get_param("ai_chatbot.model") or CLAUDE_DEFAULT_MODEL
        try:
            resp = requests.post(
                CLAUDE_URL,
                headers={
                    "x-api-key": api_key.strip(),
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={"model": model, "max_tokens": 1000, "system": system, "messages": history},
                timeout=60,
            )
            resp.raise_for_status()
            data = resp.json()
        except requests.RequestException as e:
            detail = getattr(getattr(e, "response", None), "text", "") or str(e)
            raise UserError(_("API error: %s") % detail)
        return "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")

    def action_send(self):
        self.ensure_one()
        text = (self.user_input or "").strip()
        if not text:
            raise UserError(_("Write a message first."))

        icp = self.env["ir.config_parameter"].sudo()
        provider = (icp.get_param("ai_chatbot.provider") or "ollama").lower()
        system = icp.get_param("ai_chatbot.system_prompt") or DEFAULT_SYSTEM

        history = [
            {"role": m.role, "content": m.content}
            for m in self.message_ids.sorted("id")
        ]
        history.append({"role": "user", "content": text})

        if provider == "claude":
            answer = self._call_claude(icp, system, history)
        else:
            answer = self._call_ollama(icp, system, history)
        answer = answer or _("(empty response)")

        self.env["ai.chatbot.message"].create([
            {"conversation_id": self.id, "role": "user", "content": text},
            {"conversation_id": self.id, "role": "assistant", "content": answer},
        ])
        if self.name == _("New conversation"):
            self.name = text[:50]
        self.user_input = False
        return True


class AiChatbotMessage(models.Model):
    _name = "ai.chatbot.message"
    _description = "AI Chatbot Message"
    _order = "id"

    conversation_id = fields.Many2one("ai.chatbot.conversation", required=True, ondelete="cascade")
    role = fields.Selection([("user", "User"), ("assistant", "Assistant")], required=True)
    content = fields.Text(required=True)
