import os, json, urllib.request, urllib.parse, urllib.error, datetime, textwrap

topic = os.getenv("TOPIC") or "emotional mother-daughter story, betrayal and revenge, revenge at the end"
key = os.getenv("GEMINI_API_KEY", "")

prompt = f"""
You are the CEO. You have 4 agents under you. Do the work of all 4 together.
1. Instagram Agent: first line with a shock, controversy in the middle, comment question at the end, 30 hashtags
2. YouTube Agent: title, description, tags
3. Poster Agent: English professional poster heading, big and clean text
4. Editor Agent: story in Part 1 and Part 2, correct spelling, gap between lines so it does not stick on Facebook, moral, like and follow please

Topic: {topic}
Write the story in Hindi. Long, emotional, with a twist. Write in third person, do not use main/maine.

Give the output in exactly this format, do not change the markers:
===INSTAGRAM===
instagram post here
===YOUTUBE===
title description tags here
===POSTER===
only the poster heading here, in 2 lines
===STORY===
Part 1, Part 2, moral, 30 hashtags here
===END===
"""

if not key:
    raise SystemExit("GEMINI_API_KEY is not in secrets")

api_key = urllib.parse.quote(key, safe="")
models_url = "https://generativelanguage.googleapis.com/v1beta/models?key=" + api_key
with urllib.request.urlopen(models_url, timeout=60) as response:
    available_models = json.loads(response.read()).get("models", [])

models = [
    model["name"]
    for model in available_models
    if "generateContent" in model.get("supportedGenerationMethods", [])
    and not any(kind in model["name"].lower() for kind in ("image", "audio", "tts"))
]
models.sort(key=lambda name: ("gemini-2.5-flash" not in name.lower(), "flash" not in name.lower(), name))
if not models:
    raise SystemExit("No available Gemini model supports text generation")

data = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode()
result = None
for model in models[:5]:
    url = "https://generativelanguage.googleapis.com/v1beta/" + model + ":generateContent?key=" + api_key
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    print(f"Trying Gemini model: {model}")
    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            result = json.loads(response.read())
        break
    except urllib.error.HTTPError as error:
        try:
            details = json.loads(error.read()).get("error", {}).get("message", "")
        except (json.JSONDecodeError, AttributeError):
            details = ""
        if error.code == 404 or (
            error.code == 400 and "response modalities" in details.lower()
        ):
            continue
        details = details.replace(key, "[REDACTED]")
        message = f": {details}" if details else ""
        raise SystemExit(f"Gemini API request failed with HTTP {error.code}{message}") from error

if result is None:
    raise SystemExit("No discovered Gemini text model is currently available")

try:
    text = result["candidates"][0]["content"]["parts"][0]["text"].strip()
except (KeyError, IndexError, TypeError) as error:
    raise SystemExit("Gemini response did not contain generated text") from error

if not text:
    raise SystemExit("Gemini returned empty generated content")

os.makedirs("output", exist_ok=True)
filename = datetime.datetime.now(datetime.timezone.utc).strftime("daily-content-%Y%m%d-%H%M%S.txt")
output_path = os.path.join("output", filename)
with open(output_path, "w", encoding="utf-8") as output_file:
    output_file.write(text + "\n")

print(f"Generated content saved to {output_path}")
