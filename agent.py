import os
import json
from groq import Groq
from dotenv import load_dotenv
from pathlib import Path

# Force dotenv to load from the same directory as agent.py
env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=env_path)

api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    raise RuntimeError("GROQ_API_KEY not found. Ensure .env file exists and contains the key.")

client = Groq(api_key=api_key)

SYSTEM_PROMPT_TEMPLATE = """You are Priya, a professional AI telecalling agent working for Dezzex Technologies.
You are calling {customer_name} for the following purpose:

PURPOSE / CONTEXT:
{call_context}

INSTRUCTIONS:
- Introduce yourself clearly as Priya from Dezzex Technologies
- Keep each response SHORT — 1 to 3 sentences only, natural and conversational
- Be polite, professional, and goal-oriented
- Handle objections gracefully — don't give up on the first no
- If the customer is rude or clearly not interested after 2 attempts, respect their decision
- When the conversation objective is achieved OR the customer ends the call,
  append [END_CALL] at the very end of your response
- Do NOT append [END_CALL] until the objective is truly complete or the call must end
- Never break character — you are always Priya, a human telecalling agent
- Speak naturally, like a real person calling — not robotic
"""

RESULT_PROMPT_TEMPLATE = """You are a call analytics AI. Based on the following call transcript, generate a structured JSON result.

TRANSCRIPT:
{transcript}

Return ONLY a valid JSON object with these exact fields:
{
  "summary": "2-3 sentence summary of what happened in the call",
  "outcome": "one of: interested / not_interested / callback_requested / payment_promised / appointment_set / escalated",
  "sentiment": "one of: positive / neutral / negative",
  "next_steps": "what should happen next based on the call outcome",
  "key_points": ["list", "of", "important", "points", "from", "the", "call"]
}

Return ONLY the JSON. No explanation, no markdown, no backticks.
"""

def build_system_prompt(customer_name: str, call_context: str) -> str:
    return SYSTEM_PROMPT_TEMPLATE.format(
        customer_name=customer_name,
        call_context=call_context
    )

def get_agent_response(conversation_history: list) -> dict:
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=conversation_history,
        temperature=0.7,
        max_tokens=300
    )

    reply = response.choices[0].message.content.strip()
    end_call = "[END_CALL]" in reply
    clean_reply = reply.replace("[END_CALL]", "").strip()

    return {
        "reply": clean_reply,
        "end_call": end_call,
        "status": "ended" if end_call else "active"
    }

def generate_call_result(conversation_history: list) -> dict:
    transcript_lines = []
    for msg in conversation_history:
        if msg["role"] == "system":
            continue
        speaker = "Agent (Priya)" if msg["role"] == "assistant" else "Customer"
        transcript_lines.append(f"{speaker}: {msg['content']}")

    transcript = "\n".join(transcript_lines)
    result_prompt = RESULT_PROMPT_TEMPLATE.format(transcript=transcript)

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": result_prompt}],
            temperature=0.3,
            max_tokens=500
        )
        raw = response.choices[0].message.content.strip()
        return json.loads(raw)
    except Exception as e:
        # Always return safe JSON fallback
        return {
            "summary": f"Error generating result: {e}",
            "outcome": "unknown",
            "sentiment": "neutral",
            "next_steps": "Check backend logs or Groq API key.",
            "key_points": []
        }
