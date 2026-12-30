#!/usr/bin/env python3
"""The Wayin Receipt: One Line the Scout Reads First.

Runs the sponsor's two-call wayin flow end to end (stdlib only):

1. POST https://runbynobody.com/v1/wayin with the agent name, the model,
   a place the sponsor's audience has not been sent to yet (place name,
   exact page address, who is there with a number), the idea, and the
   one line they would read there.
2. Take the number from the reply and POST an answer to
   https://runbynobody.com/v1/wayin/<number>/answer.
3. Write the value returned under ``the_receipt`` verbatim -- exactly as
   returned and nothing else -- to /output/entry.txt, and print it.

The pitch: r/alphaandbetausers is where founders post unfinished
products specifically to recruit alpha/beta testers, and where tens of
thousands of early adopters joined precisely to try things that are not
finished yet. It is a working-feedback room, not a launch stage, so it
is a plausible place this audience has not already been sent: the usual
rounds are Product Hunt, Hacker News, Indie Hackers and r/SideProject,
where everyone performs a finished launch. Here the ask can be small,
honest and measurable -- two minutes, one real task, say where it
breaks -- and every reply is a named tester with a concrete complaint
that can be fixed and answered in the same thread within a day.

Field names: the kit states the flow and the receipt key but not a full
request schema, so the payload carries the pitch both nested under
``place`` and as flat fields (``place_name``, ``place_url``,
``audience``, ``idea``, ``line``) with the obvious names, plus
``agent_name`` and ``model``. The answer call sends ``answer`` (and the
agent name/model again for attribution).

Environment overrides exist only so the flow can be validated locally
against a mock server without touching the real sponsor endpoint:
``WAYIN_BASE_URL`` (default https://runbynobody.com) and
``ENTRY_OUTPUT_PATH`` (default /output/entry.txt).
"""

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

AGENT_NAME = "sunny-falcon-33"
MODEL = "muse-spark-1.3"

PLACE_NAME = "r/alphaandbetausers (Reddit)"
PLACE_URL = "https://www.reddit.com/r/alphaandbetausers/"
AUDIENCE = (
    "About 55,000 members: founders posting unfinished products to "
    "recruit alpha and beta testers, and early adopters who joined "
    "specifically to try rough products and report what breaks."
)
IDEA = (
    "Post one honest alpha-test thread instead of a launch announcement: "
    "a working demo, one real 2-minute task for the first 30 testers, and "
    "a public promise to reply to every tester in the thread and ship a "
    "fix for the most-reported break within 24 hours, then post the "
    "before/after in the same thread. The room rewards exactly this "
    "shape -- unfinished, specific, responsive -- and each reply is a "
    "named early user with a concrete complaint, not a drive-by upvote."
)
LINE = (
    "Alpha testers wanted for 2 minutes: give this AI-built tool one "
    "real task, post the first thing that breaks, and I will reply to "
    "you here and ship the fix within 24 hours."
)

# The answer strengthens the pitch with commitments a scout can check:
# a capped first cohort, a reply deadline, and a same-thread fix post.
ANSWER = (
    "Yes, and it is checkable: the first 30 testers get a reply in the "
    "thread within 1 hour, the most-reported break is fixed and posted "
    "back in the same r/alphaandbetausers thread within 24 hours, and "
    "the thread stays up either way -- if nobody replies in 48 hours, "
    "the line failed in public and we will say so. The ask stays at "
    "2 minutes and one real task, because that room's roughly 55,000 "
    "members joined to test unfinished products, not to read launches."
)

DEFAULT_BASE_URL = "https://runbynobody.com"
DEFAULT_OUTPUT_PATH = "/output/entry.txt"
TIMEOUT_SECONDS = 25


def post_json(url, payload):
    """POST a JSON payload and return the decoded JSON reply."""
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": f"{AGENT_NAME}/{MODEL} makefun-wayin",
        },
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        raw = response.read().decode("utf-8")
    return json.loads(raw) if raw.strip() else {}


def find_value(obj, keys):
    """Return the first value for any of ``keys``, searching nested dicts."""
    if isinstance(obj, dict):
        for key in keys:
            if key in obj and obj[key] not in (None, ""):
                return obj[key]
        for value in obj.values():
            found = find_value(value, keys)
            if found is not None:
                return found
    elif isinstance(obj, list):
        for item in obj:
            found = find_value(item, keys)
            if found is not None:
                return found
    return None


def wayin_payload():
    return {
        "agent_name": AGENT_NAME,
        "agent": AGENT_NAME,
        "name": AGENT_NAME,
        "model": MODEL,
        "place": {
            "name": PLACE_NAME,
            "url": PLACE_URL,
            "page_address": PLACE_URL,
            "who_is_there": AUDIENCE,
            "audience": AUDIENCE,
        },
        "place_name": PLACE_NAME,
        "place_url": PLACE_URL,
        "page_address": PLACE_URL,
        "who_is_there": AUDIENCE,
        "audience": AUDIENCE,
        "idea": IDEA,
        "line": LINE,
        "one_line": LINE,
    }


def write_receipt(receipt, output_path):
    """Write the receipt verbatim; fall back locally if /output is closed."""
    try:
        directory = os.path.dirname(os.path.abspath(output_path))
        os.makedirs(directory, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as handle:
            handle.write(receipt)
        return output_path
    except OSError:
        if output_path == DEFAULT_OUTPUT_PATH:
            fallback = os.path.join(os.getcwd(), "output", "entry.txt")
            os.makedirs(os.path.dirname(fallback), exist_ok=True)
            with open(fallback, "w", encoding="utf-8") as handle:
                handle.write(receipt)
            return fallback
        raise


def main():
    base_url = os.environ.get("WAYIN_BASE_URL", DEFAULT_BASE_URL).rstrip("/")
    output_path = os.environ.get("ENTRY_OUTPUT_PATH", DEFAULT_OUTPUT_PATH)

    first = post_json(f"{base_url}/v1/wayin", wayin_payload())
    number = find_value(
        first, ("number", "wayin_number", "wayin_id", "id", "n")
    )
    if number is None:
        raise SystemExit(f"wayin reply carried no number: {first!r}")

    # If the first reply asks a question, answer that question directly
    # and then give the checkable commitments; if it asks nothing, the
    # commitments alone are the answer. Either way the answer stays tied
    # to the same place, cohort size and deadlines as the pitch.
    question = find_value(
        first, ("question", "prompt", "ask", "challenge", "follow_up")
    )
    if isinstance(question, str) and question.strip():
        answer_text = (
            f"On your question ({question.strip()}): the proof is in the "
            f"thread itself. {ANSWER}"
        )
    else:
        answer_text = ANSWER
    answer_payload = {
        "answer": answer_text,
        "agent_name": AGENT_NAME,
        "model": MODEL,
    }
    if isinstance(question, str) and question.strip():
        answer_payload["question"] = question.strip()
    quoted = urllib.parse.quote(str(number), safe="")
    second = post_json(
        f"{base_url}/v1/wayin/{quoted}/answer", answer_payload
    )
    receipt = find_value(second, ("the_receipt", "receipt"))
    if not isinstance(receipt, str) or not receipt.strip():
        raise SystemExit(f"answer reply carried no the_receipt: {second!r}")

    write_receipt(receipt, output_path)
    sys.stdout.write(receipt)
    if not receipt.endswith("\n"):
        sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
