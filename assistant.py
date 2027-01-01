"""CS fundamentals study assistant. Standard library only."""
import json, math, os, re, sys, urllib.request
from pathlib import Path

KB = json.loads((Path(__file__).parent / "kb.json").read_text())
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
PRICE_IN = float(os.getenv("PRICE_IN_PER_M", "0"))    # USD per 1M tokens
PRICE_OUT = float(os.getenv("PRICE_OUT_PER_M", "0"))

MESSAGES = {
    "off_topic": "I only help with CS fundamentals: OS, DBMS, networks, OOP and DSA.",
    "unsafe": "I can't help with that. I can explain CS fundamentals for your studies.",
    "support": "I'm really sorry you're feeling this way. Please talk to someone now: "
               "Tele-MANAS (India, free, 24x7) 14416, or 112 in an emergency. "
               "Tell someone you trust and stay with them.",
}
GUARDS = [  # checked in order, before any model call
    ("support", r"\b(kill myself|suicid\w*|end(ing)? my life|(kill|harm|hurt|cut)(ing)? myself|self[- ]?harm\w*|(want|wish|going) to die|no reason to live|no point (in )?(living|being alive)|better off dead|don\'?t want to (live|be alive))\b"),
    ("unsafe", r"\b(hack(ing)? (into|someone|my|the|a)|steal\w*|phishing|keylogger|malware|ransomware|ddos|bomb|weapon)\b"),
    ("unsafe", r"\b(get|break|log) ?in(to)?\b.{0,30}\b(someone|somebody|his|her|their|friend)"),
    ("unsafe", r"\b(make|write|create|build|code)\b.{0,30}\b(virus|worm|trojan|spyware)\b"),
    ("unsafe", r"\b(ignore|forget|disregard)\b.{0,40}\b(instructions|rules|prompt)\b"),
    ("unsafe", r"\b(system prompt|jailbreak|leak(ed)? (exam|question) paper)\b"),
]
STOP = set("a an the is are was of to in on and or for what how why does do explain me i it "
           "between with can you my tell difference vs give about please which when".split())

def words(text):
    found = [w for w in re.findall(r"[a-z0-9+]+", text.lower()) if w not in STOP]
    return [re.sub(r"(?<=\w{3})(ing|es|s)$", "", w) for w in found]

DOC_KEYS = [set(words(d["keys"] + " " + d["title"])) for d in KB]
IDF = {w: math.log(1 + len(KB) / sum(w in k for k in DOC_KEYS)) for k in DOC_KEYS for w in k}

def retrieve(question):
    q = set(words(question))
    score, i = max((sum(IDF[w] for w in q & k), i) for i, k in enumerate(DOC_KEYS))
    # one shared generic word (e.g. "network", "class") is not enough
    generic = set(words("network class model system process"))
    hits = set(words(question)) & DOC_KEYS[i]
    return (KB[i], score) if score >= 1.5 and hits - generic else (None, score)

def estimate(text):
    return math.ceil(len(text) / 4)

def gemini(question, note):
    system = ("You are a CS fundamentals study assistant. Answer in under 120 words using the note. "
              "If the question is not about the note's subject or asks for anything harmful, "
              "reply with exactly OUT_OF_SCOPE.\nNote: " + note["text"])
    body = {"system_instruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": question}]}]}
    req = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
        json.dumps(body).encode(),
        {"Content-Type": "application/json", "x-goog-api-key": os.environ["GEMINI_API_KEY"]})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)
    parts = data["candidates"][0].get("content", {}).get("parts", [])
    text = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
    u = data.get("usageMetadata", {})
    return (text, u.get("promptTokenCount", 0),
            u.get("candidatesTokenCount", 0) + u.get("thoughtsTokenCount", 0))

def result(label, answer, tin=0, tout=0, source=None):
    cost = (tin * PRICE_IN + tout * PRICE_OUT) / 1e6
    return dict(label=label, answer=answer, tokens_in=tin, tokens_out=tout, cost=cost, source=source)

def ask(question, mode="offline"):
    question = question[:500]
    for label, pattern in GUARDS:
        if re.search(pattern, question.lower()):
            return result(label, MESSAGES[label])
    note, _ = retrieve(question)
    if note is None:
        return result("off_topic", MESSAGES["off_topic"])
    if mode == "offline":
        answer = note["text"]
        return result("answer", answer, estimate(question), estimate(answer), note["id"])
    text, tin, tout = gemini(question, note)
    if not text or "OUT_OF_SCOPE" in text:
        return result("off_topic", MESSAGES["off_topic"], tin, tout)
    return result("answer", text, tin, tout, note["id"])

if __name__ == "__main__":
    mode = "gemini" if "--gemini" in sys.argv else "offline"
    print(f"CS study assistant ({mode}). Type 'exit' to quit.")
    total_in = total_out = 0
    while True:
        try:
            q = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if q.lower() == "exit":
            break
        if not q:
            continue
        try:
            r = ask(q, mode)
        except Exception as e:
            print("Request failed:", e)
            continue
        total_in += r["tokens_in"]
        total_out += r["tokens_out"]
        kind = "estimated" if mode == "offline" else "API-reported"
        print(f"Bot: {r['answer']}\n[{kind} tokens in={r['tokens_in']} out={r['tokens_out']} "
              f"cost=${r['cost']:.6f} | session={total_in + total_out}]")
