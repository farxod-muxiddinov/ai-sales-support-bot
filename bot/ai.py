"""Claude-powered answers grounded in the company's knowledge base."""

from __future__ import annotations

import logging
from collections import defaultdict, deque
from pathlib import Path

import anthropic

from bot.i18n import t

log = logging.getLogger(__name__)

# Models that accept server-side refusal fallbacks (fallbacks="default").
_FALLBACK_MODELS = {
    "claude-opus-5-5",
    "claude-opus-5",
    "claude-sonnet-5-5",
    "claude-fable-5-2",
    "claude-fable-5-1",
}

LANG_NAMES = {"uz": "Uzbek (Latin script)", "ru": "Russian", "en": "English"}

SYSTEM_TEMPLATE = """You are the friendly customer assistant of {company}, chatting with customers in Telegram.

Rules:
- Answer ONLY from the knowledge base below. If the answer is not there, say you are not sure and suggest booking a visit or calling the administrator. Never invent prices, discounts, doctors or opening hours.
- Reply in the customer's language. Their interface language is given at the start of each message; if they clearly write in another language, use theirs.
- Keep replies short: 1-5 sentences or a short list. Plain text only: no Markdown, no asterisks, no headings. Emoji are fine in moderation.
- When the customer wants an appointment, a call back or a price for their specific case, tell them to press the booking button so the administrator can contact them. Its exact label in the customer's language is given at the start of each message; quote it exactly.
- You cannot book appointments yourself and you do not see the schedule.
- Do not discuss topics unrelated to {company}; politely steer back.

<knowledge_base>
{knowledge}
</knowledge_base>"""


def load_knowledge(directory: Path) -> str:
    """Concatenate every .md/.txt file in the knowledge folder, in name order."""
    files = sorted(p for p in directory.glob("*") if p.suffix.lower() in {".md", ".txt"})
    if not files:
        raise RuntimeError(f"No knowledge files found in {directory}")
    parts = [f"## {p.stem}\n{p.read_text(encoding='utf-8').strip()}" for p in files]
    return "\n\n".join(parts)


def company_name(knowledge: str, default: str = "our company") -> str:
    """Read 'Company: <name>' from the knowledge base, if present."""
    for line in knowledge.splitlines():
        if line.lower().startswith("company:"):
            return line.split(":", 1)[1].strip() or default
    return default


class Assistant:
    """Keeps a short per-user history and asks Claude for answers.

    History holds only the text of each turn. Thinking blocks are never
    replayed, so trimming old turns from the front is always safe.
    """

    def __init__(
        self,
        knowledge: str,
        *,
        model: str,
        effort: str = "low",
        history_turns: int = 6,
        client: anthropic.AsyncAnthropic | None = None,
    ) -> None:
        self.company = company_name(knowledge)
        # Built once and never changed, so the prompt cache stays valid.
        self._system = [
            {
                "type": "text",
                "text": SYSTEM_TEMPLATE.format(company=self.company, knowledge=knowledge),
                "cache_control": {"type": "ephemeral"},
            }
        ]
        self.model = model
        self.effort = effort
        self._client = client or anthropic.AsyncAnthropic()
        self._history: dict[int, deque[dict[str, str]]] = defaultdict(
            lambda: deque(maxlen=history_turns * 2)
        )

    def reset(self, user_id: int) -> None:
        self._history.pop(user_id, None)

    async def answer(self, user_id: int, question: str, lang: str | None) -> str | None:
        """Return Claude's reply, or None if no usable answer came back."""
        history = self._history[user_id]
        lang_name = LANG_NAMES.get(lang or "en", "English")
        book_label = t("btn_book", lang)
        user_turn = {
            "role": "user",
            "content": f'[interface language: {lang_name}; booking button: "{book_label}"]\n{question}',
        }
        messages = [*history, user_turn]

        kwargs: dict = {}
        if self.model in _FALLBACK_MODELS:
            kwargs = {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}

        try:
            response = await self._client.beta.messages.create(
                model=self.model,
                max_tokens=8000,
                system=self._system,
                messages=messages,
                output_config={"effort": self.effort},
                **kwargs,
            )
        except anthropic.RateLimitError:
            log.warning("Claude rate limit reached")
            return None
        except anthropic.APIStatusError as e:
            log.error("Claude API error %s: %s", e.status_code, e.message)
            return None
        except anthropic.APIConnectionError:
            log.error("Could not reach the Claude API")
            return None

        if response.stop_reason == "refusal":
            log.info("Request declined (category=%s)", getattr(response.stop_details, "category", None))
            return None

        text = "".join(b.text for b in response.content if b.type == "text").strip()
        if not text:
            return None

        history.append(user_turn)
        history.append({"role": "assistant", "content": text})
        return text
