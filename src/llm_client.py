import json
import os
import urllib.request
import urllib.error
from pathlib import Path
from dotenv import load_dotenv


# Load environment variables from the project root
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {
            "type": "string"
        },
        "investigation_questions": {
            "type": "array",
            "items": {"type": "string"}
        }
    },
    "required": [
        "summary",
        "investigation_questions"
    ]
}


def validate_explanation(result):

    if not isinstance(result, dict):
        raise ValueError("Expected a JSON object.")

    if set(result) != set(SCHEMA["required"]):
        raise ValueError("Unexpected output fields.")

    summary = result["summary"]
    questions = result["investigation_questions"]

    if not isinstance(summary, str) or not summary.strip():
        raise ValueError("Invalid summary.")

    if not isinstance(questions, list) or not 1 <= len(questions) <= 5:
        raise ValueError("Invalid investigation questions.")

    if not all(
        isinstance(q, str) and q.strip()
        for q in questions
    ):
        raise ValueError("Invalid question.")

    return result


def generate_structured(prompt, schema, validator):

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        return {
            "status": "skipped",
            "reason": "Gemini API key not configured."
        }

    model = os.getenv(
        "GEMINI_MODEL",
        "gemini-3.5-flash-lite"
    )

    url = (
        "https://generativelanguage.googleapis.com"
        f"/v1beta/models/{model}:generateContent"
    )


    payload = {
        "contents": [
            {
                "parts": [{"text": prompt}]
            }
        ],
        "generationConfig": {
            "responseMimeType": "application/json",
            "responseJsonSchema": schema,
            "maxOutputTokens": 2048
        }
    }

    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key
        },
        method="POST"
    )

    try:

        with urllib.request.urlopen(
            request, timeout=60
        ) as response:

            data = json.load(response)

        candidate = data["candidates"][0]

        if candidate.get("finishReason") != "STOP":
            # raise ValueError("Incomplete model response.")
            raise ValueError(
                f"Incomplete model response: {candidate.get('finishReason')}"
            )
        
        parts = candidate["content"]["parts"]

        text = "".join(
            part.get("text", "")
            for part in parts
            if not part.get("thought")
        )

        result = validator(json.loads(text))

        return {
            "status": "generated_unverified",
            "model": model,
            "result": result
        }

    # except urllib.error.HTTPError as error:

    #     return {
    #         "status": "failed",
    #         "reason": f"Gemini API HTTP error: {error.code}"
    #     }

    except urllib.error.HTTPError as error:

        try:
            details = json.loads(error.read())
            api_error = details.get("error", {})

            message = str(
                api_error.get("message", "Unknown API error")
            ).replace(api_key, "[REDACTED]")

            status = api_error.get("status", "UNKNOWN")

        except (ValueError, AttributeError, TypeError):
            message = "Unable to read API error details."
            status = "UNKNOWN"

        return {
            "status": "failed",
            "http_code": error.code,
            "api_status": status,
            "reason": message
        }

    except (
        urllib.error.URLError,
        TimeoutError,
        KeyError,
        IndexError,
        TypeError,
        ValueError
    ) as error:

        message = str(error).replace(api_key, "[REDACTED]")

        return {
            "status": "failed",
            "error_type": type(error).__name__,
            "reason": message[:300]
        }
#
#strict prompt - handles hallucination
def generate_explanation(findings):

    prompt = """
    Act as a financial analysis assistant.

    Explain the provided screening findings.
    Treat unavailable metrics as unknown.
    Do not invent figures, causes, or external evidence.
    Do not change the screening results.
    Do not predict bankruptcy or fraud.
    Do not provide investment recommendations.

    Give a short qualitative summary and
    one to five relevant investigation questions.

    Screening findings:
    """ + json.dumps(findings)

    return generate_structured(
        prompt,
        SCHEMA,
        validate_explanation
    )
    