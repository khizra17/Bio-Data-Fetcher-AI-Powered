# src/ai/ai_summary.py
import os
from dotenv import load_dotenv
load_dotenv()
GEMINI_KEY = os.getenv("GEMINI_API_KEY")

try:
    import google.generativeai as genai
    if GEMINI_KEY:
        genai.configure(api_key=GEMINI_KEY)
    else:
        genai = None
except Exception:
    genai = None

def generate_functional_summary(sequence: str, seq_type: str, gene_name: str = None, max_output_chars: int = 500):
    """
    Returns text summary or None if API not configured.
    """
    if not genai:
        return None

    # Keep a compact prompt
    prompt = (
        f"You are a concise bioinformatics assistant.\n"
        f"Sequence type: {seq_type}\n"
        f"Gene name: {gene_name or 'Unknown'}\n"
        f"Sequence (first 300 chars): {sequence[:300]}\n\n"
        f"Provide a 2-3 sentence functional summary suitable for a CSV column."
    )
    try:
        model = genai.get_model("models/text-bison-001") if hasattr(genai, "get_model") else None
        # the library may expect different calls depending on version; fall back to simple generate_text
        # Try simple generate_text if available:
        if hasattr(genai, "generate_text"):
            resp = genai.generate_text(model="models/text-bison-001", input=prompt, max_output_tokens=250)
            return resp.text if hasattr(resp, "text") else str(resp)
        # Otherwise try the higher-level API
        if model:
            out = model.generate(prompt)
            return getattr(out, "content", str(out))
    except Exception:
        return None
    return None
