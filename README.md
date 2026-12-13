# TravelAgent

A browser-based trip-planning dashboard built with Microsoft's Agent Framework
for Python and a local Ollama model.

## Requirements

- Python 3.11 or later
- [Ollama](https://ollama.com/download)

## Setup

Install Ollama, then download a small model (about 1.9 GB):

```powershell
ollama pull qwen2.5:3b
```

The 3B model runs locally on modest hardware, but smaller models can make
mistakes when following detailed instructions or estimating trip costs. Verify
travel details and prices before relying on a plan. If your computer has enough
memory, you can try the larger 7B variant (about 4.7 GB):

```powershell
ollama pull qwen2.5:7b
```

Then change `OPENAI_MODEL` in `.env` to `qwen2.5:7b`.

In PowerShell, from the project directory:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

The example `.env` connects to Ollama on your computer. It does not require an
OpenAI API key or incur OpenAI API charges. Ollama must be running while you
use the agent.

## Run

```powershell
python main.py
```

The app opens in your browser at `http://127.0.0.1:7860`. Enter the destination,
starting point, dates, budget, party size, and interests in the trip-details
panel, then select **Create my itinerary**. The chat uses the latest form
details as context, and **Start a new trip** clears the form and conversation.
