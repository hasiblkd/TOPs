import requests
from django.conf import settings


def generate_study_answer(prompt: str, extracted_text: str = "", tags: str = "") -> str:
    """Call Gemini server-side when AI_API_KEY is configured, with offline academic fallback."""
    context_prefix = ""
    if extracted_text:
        context_prefix = f"Reference PDF Notes Excerpt:\n{extracted_text[:4000]}\n\n"
    if tags:
        context_prefix += f"Subject / Topic Tags: {tags}\n\n"
    full_prompt = (
        f"You are SchoolSync's AI Study Assistant. Give a clear, structured explanation and 3 concise study tips.\n\n"
        f"{context_prefix}Student Question: {prompt}"
    )

    api_key = getattr(settings, "AI_API_KEY", "")
    if api_key and api_key != "your_ai_key":
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}"
        try:
            resp = requests.post(
                url,
                json={"contents": [{"parts": [{"text": full_prompt}]}]},
                timeout=20,
            )
            if resp.status_code == 200:
                data = resp.json()
                candidates = data.get("candidates") or []
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    text = "".join(p.get("text", "") for p in parts).strip()
                    if text:
                        return text
        except Exception:
            pass

    # Deterministic structured academic fallback when API key isn't configured
    summary_hint = ""
    if extracted_text:
        snippet = " ".join(extracted_text.split()[:45])
        summary_hint = f"\n\nPDF Context Detected: \"{snippet}...\""
    tag_hint = f" [{tags}]" if tags else ""
    return (
        f"Study Explanation{tag_hint}:\n"
        f"Regarding \"{prompt}\": break the concept into core definitions, worked examples, and active-recall self-testing."
        f"{summary_hint}\n\n"
        "Study Tips:\n"
        "1. Summarize key formulas or terms in your own words.\n"
        "2. Solve 3 practice problems from easy to exam level.\n"
        "3. Review mistakes after 24 hours using spaced repetition."
    )
