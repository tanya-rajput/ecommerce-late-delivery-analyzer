"""Optional Gemini summary with a number check and a rule-based fallback."""
import logging
import re

from google import genai
from google.genai import errors, types

from src import config, metrics

log = logging.getLogger("delivery.ai")


def build_payload(results):
    """Only totals. No IDs, names of people or rows."""
    k = metrics.kpis(results)

    def rounded(value):
        return None if value is None or value != value else round(float(value), 1)

    return {
        "eligible_orders": int(k["orders"]),
        "on_time_percent": rounded(k["on_time_pct"]),
        "late_percent": rounded(k["late_pct"]),
        "average_delay_days_of_late_orders": rounded(k["avg_delay"]),
        "median_delay_days_of_late_orders": rounded(k["median_delay"]),
        "order_value_affected_BRL": rounded(k["late_value"]),
        "suggested_actions": metrics.recommendations(results),
    }


def rule_summary(payload):
    return "\n".join([
        f"- {payload['eligible_orders']:,} eligible orders: "
        f"{metrics.fmt(payload['on_time_percent'], 'pct')} on time, "
        f"{metrics.fmt(payload['late_percent'], 'pct')} late.",
        f"- Average delay of late orders: {metrics.fmt(payload['average_delay_days_of_late_orders'], 'days')}; "
        f"order value affected: {metrics.fmt(payload['order_value_affected_BRL'], 'money')}.",
        f"- {payload['suggested_actions'][0]}",
    ])


NUMBER = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")


def numbers_ok(reply, payload):
    """Every number in the reply must match a sent number (rounding allowed)."""
    allowed = [float(n.replace(",", "")) for n in NUMBER.findall(str(payload))]
    text = re.sub(r"(?m)^\s*(?:\d+[.)]|[-*•])\s+", "", reply)  # ignore list numbering
    for token in NUMBER.findall(text):
        clean = token.replace(",", "")
        decimals = len(clean.split(".")[1]) if "." in clean else 0
        if not any(abs(round(a, decimals) - float(clean)) < 1e-9 for a in allowed):
            return False
    return True


def summarize(payload, api_key, model):
    """Return (text, message, used_ai). Never raises."""
    def fallback(message):
        log.warning("AI summary not used: %s", message)
        return rule_summary(payload), message, False

    if not payload["eligible_orders"]:
        return "No orders match these filters.", "Nothing to summarise.", False
    if not api_key or not model:
        return fallback("Add GEMINI_API_KEY and GEMINI_MODEL to use AI.")
    prompt = ("Write exactly 3 short bullet points for a delivery manager. Use only the numbers given. "
              "Write numbers as digits. Do not claim causes.\n" + str(payload))
    try:
        client = genai.Client(api_key=api_key,
                              http_options=types.HttpOptions(timeout=config.AI_TIMEOUT_MS))
        reply = (client.models.generate_content(model=model, contents=prompt).text or "").strip()
    except errors.APIError as error:
        messages = {400: "The request was rejected. Check the API key and model name.",
                    401: "The API key was rejected.", 403: "The API key was rejected.",
                    404: "Model not found. Check GEMINI_MODEL.",
                    429: "Rate limit reached. Try again later."}
        return fallback(messages.get(error.code, "The AI service had an error."))
    except Exception as error:  # keep the app running; log the type only
        # match by class name: google-genai versions use different network libraries
        names = " ".join(cls.__name__ for cls in type(error).__mro__)
        if "Timeout" in names:
            return fallback("The AI request timed out.")
        if "Connect" in names or "Transport" in names or "Network" in names:
            return fallback("No internet connection to the AI service.")
        return fallback(f"Unexpected AI error ({type(error).__name__}).")
    if not reply:
        return fallback("The AI returned an empty reply.")
    if not numbers_ok(reply, payload):
        return fallback("The AI used a number that was not in the data.")
    log.info("AI summary created")
    return reply, "Written by AI. Check it before you share it.", True
