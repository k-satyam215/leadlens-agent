# LeadLens

Turn public company websites into structured leads using headless Chrome and a local language model.

[Terminal walkthrough · 2 min 15 s](demo.mp4) · [Reviewed sample](output.json)

## Run locally

Use Python 3.11+, Google Chrome and Ollama. Start Ollama from the desktop app or run `ollama serve` in a separate terminal.

```sh
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS / Linux instead
# source .venv/bin/activate
python -m pip install -r requirements.txt
ollama pull qwen3:4b
python main.py postman.com supabase.com vapi.ai --out leads.json
python -m unittest -v
```

No API key is required. Optional settings in a local `.env` file are shown below.

```ini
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
2. **extract.py** preserves mailto links and public profiles before removing boilerplate. It sends bounded excerpts to Ollama with a Pydantic JSON schema. Company-domain addresses replace model guesses. Names require leadership context on a company page. Profile URLs must occur in collected links. These checks reduce errors but cannot prove identity.
3. **main.py** checkpoints JSON after each company. Inspect status and errors for partial coverage or failed extraction. Usage reports local inference tokens. API charges are zero, excluding local compute.

## Sample and limitations

The sample comes from 13 rendered pages and a Qwen3 0.6B run. The video condenses captured terminal logs and shows the reviewed results. Fields listed in reviewed_fields were edited after source review. The small model copied cookie text and confused customer executives with company leadership. The sample corrects these issues and includes a third founder named on Postman's about page. The code adds a leadership filter after that run. Fresh inference will differ.

Confidence is a heuristic. The model estimate is capped by page coverage (0.40 plus 0.05 per page up to four), company email (0.15), leadership (0.20) and a profile link (0.05). Reviewed scores reflect editorial judgment within those limits. Empty arrays mean no verified match in the selected evidence. Check sources before outreach. This CLI is intended for trusted local inputs, without external people search or challenge bypass.
