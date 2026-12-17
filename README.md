# LeadLens

Turn public company websites into structured leads using headless Chrome and Groq or Ollama.

[Narrated demo · 2 min 42 s](https://github.com/k-satyam215/leadlens-agent/raw/refs/heads/main/demo.mp4) · [Groq sample](output.json)

## Run locally

Use Python 3.11+ and Chrome. Create a private .env with GROQ_API_KEY set to your own key. Groq receives selected public website text. For local-only inference omit the key, install Ollama, start it and run `ollama pull qwen3:4b`.

```sh
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS / Linux instead
# source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py postman.com supabase.com vapi.ai --out leads.json
python -m unittest -v
```

With a Groq key the default model is openai/gpt-oss-20b. Override with GROQ_MODEL. Provider failures trigger a local Ollama attempt. Optional settings in a local `.env` file are shown below.

```ini
GROQ_MODEL=openai/gpt-oss-20b
MODEL=qwen3:4b
OLLAMA_URL=http://127.0.0.1:11434
CHANNEL=chrome
```

For bundled Chromium, run `python -m playwright install chromium` and set CHANNEL=chromium. For low memory machines pull qwen3:0.6b and change MODEL accordingly. Smaller models need more review.

## Inspect a run

```sh
python main.py --collect --cache evidence
python main.py --cache evidence --out leads.json
```

Omitting domains selects the three sample companies. Use bare lowercase domains you trust. The first command refreshes evidence. The second reads saved pages when available and runs inference. Cache files have no expiry. Without --out, runs overwrite output.json.

1. **crawl.py** prioritizes company, team and contact links on the root and www hosts. Each domain gets up to five unique pages and seven candidate URLs. Chrome executes JavaScript with a short settling window. Static HTTP is used if Chrome cannot launch. Slow components may be missed. Challenges and HTTP failures are recorded.
2. **extract.py** preserves mailto links and public profiles before removing boilerplate. It sends bounded excerpts to the configured provider with a Pydantic JSON schema. Company-domain addresses replace model guesses. Names require leadership context on a company page. Profile URLs must occur in collected links. These checks reduce errors but cannot prove identity.
3. **main.py** checkpoints JSON after each company. Inspect status and errors for partial coverage or failed extraction. Usage reports local inference tokens. Groq cost is null because billing varies. Token counts cover the successful response.

## View results in Chrome

Run `python report.py leads.json` and open leads.html in Chrome. With default paths, run `python main.py` then `python report.py` and open output.html.

## Sample and limitations

The current JSON is direct Groq output on cached evidence from 13 rendered pages. The narrated walkthrough shows VS Code Web, a replay of captured crawl logs, test results and the HTML report. The small local model confused customer executives with founders. The contextual filter reduces this risk but can miss real founders. Confidence is a heuristic capped by page coverage, email, team and profile evidence. Empty fields indicate gaps in the selected pages. Use trusted public domains only.

