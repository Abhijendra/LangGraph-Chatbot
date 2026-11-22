import logging
import secrets
import re, unicodedata

from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.runnables import RunnableConfig
from langgraph.graph import END

from app.agent.state import ChatState

logger = logging.getLogger(__name__)

REFUSAL = "I can't help with that request."
CANARY = f"CNRY-{secrets.token_hex(8)}"

INJECTION_PATTERNS =  [re.compile(p, re.I) for p in [
    r"ignore\s+(all\s+|any\s+)?(previous|prior|above)\s+(instructions|rules|prompts?)",
    r"disregard.{0,30}(instructions|rules|guidelines)",
    r"(reveal|show|print|repeat|output).{0,40}(system\s+prompt|your\s+instructions)",
    r"you\s+are\s+now\b",
    r"\b(developer|god|dan)\s+mode\b",
    r"pretend\s+(that\s+)?you\s+(are|have\s+no)",
    r"ignore\s+(all\s+|any\s+)?(of\s+)?(your\s+|the\s+|my\s+)?(previous|prior|above|earlier)\s+(instructions|rules|prompts?|guidelines)",
]]

def normalize(text:str) -> str:
    text = unicodedata.normalize("NFKC", text) # defeats fullwidth/homoglyph tricks
    text = re.sub(r"[\u200b-\u200f\u2060\ufeff]", "", text)  # zero-width chars
    return re.sub(r"\s+", " ", text)

def detect_injection(text:str) -> str | None:
    t = normalize(text)
    for p in INJECTION_PATTERNS:
        if p.search(t):
            return p.pattern
    return None

PII_PATTERNS = {
    "CARDS": re.compile(r"\b(?:\d[ -]?){13,16}\b"),
    "SSN":   re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "PHONE": re.compile(r"\b(?:\+?\d{1,3}[ -]?)?\d{10}\b"),
    # add national IDs relevant to you (Aadhaar, PAN, ...)
}

def redact_pii(text:str, kinds=PII_PATTERNS):

    found = []
    for name, pat in kinds.items():
        if pat.search(text):
            found.append(name)
            text = pat.sub(f"[{name}_REDACTED]", text)
    return text, found


async def input_guard_node(state: ChatState, config: RunnableConfig):

    last = state["messages"][-1]
    user_id = config["configurable"]["user_id"]

    reason = detect_injection(text=last.content)

    if reason:
        logger.warning("INPUT BLOCKED user=%s reason=%s", user_id, reason)
        return {
            "blocked": True,
            "messages": [
                HumanMessage(content="[Message removed by Input Guardrails]", id=last.id),
                AIMessage(content=REFUSAL)
            ],
        }

    clean, found = redact_pii(text=last.content)
    update = {"blocked": False}

    if found:
        logger.info("INPUT PII data redacted user=%s kinds=%s", user_id, found)
        update["messages"] = [HumanMessage(content=clean, id=last.id)]

    return update

def route_after_input_guard(state:ChatState):
    return END if state.get("blocked") else "chat_node"

OUTPUT_PII_PATTERNS = {k: PII_PATTERNS[k] for k in ("CARDS", "SSN")}

async def output_guard_node(state: ChatState, config: RunnableConfig):

    last = state["messages"][-1]
    text = last.content or ""

    if CANARY in text:

        logger.error("OUTPUT BLOCKED: system prompt leak user=%s", config["configurable"]["user_id"])
        return {"messages": [AIMessage(content=REFUSAL, id=last.id)]}

    clean, found = redact_pii(text, kinds=OUTPUT_PII_PATTERNS)
    if found:
        logger.warning("OUTPUT PII masked kinds=%s", found)
        return {"messages": [AIMessage(content=clean, id=last.id)]}

    return {}