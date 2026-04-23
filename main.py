import uuid
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Import agent functions
try:
    from agent import build_system_prompt, get_agent_response, generate_call_result
except Exception as e:
    raise RuntimeError(f"Failed to import agent module: {e}")

app = FastAPI(title="AI Telecalling Agent Demo")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

# In-memory session store
sessions = {}

# ---------- Request Models ----------
class StartCallRequest(BaseModel):
    customer_name: str
    customer_number: str
    call_context: str

class TurnRequest(BaseModel):
    call_id: str
    customer_message: str

class EndCallRequest(BaseModel):
    call_id: str

# ---------- Endpoints ----------
@app.post("/call/start")
def start_call(req: StartCallRequest):
    call_id = str(uuid.uuid4())
    system_prompt = build_system_prompt(req.customer_name, req.call_context)
    history = [{"role": "system", "content": system_prompt}]

    result = get_agent_response(history)
    history.append({"role": "assistant", "content": result["reply"]})

    sessions[call_id] = {
        "customer_name": req.customer_name,
        "customer_number": req.customer_number,
        "call_context": req.call_context,
        "history": history,
        "status": "active"
    }

    return {
        "call_id": call_id,
        "agent_message": result["reply"],
        "end_call": result["end_call"],
        "status": result["status"]
    }

@app.post("/call/turn")
def call_turn(req: TurnRequest):
    if req.call_id not in sessions:
        raise HTTPException(status_code=404, detail="Call session not found")

    session = sessions[req.call_id]
    if session["status"] != "active":
        raise HTTPException(status_code=400, detail="Call already ended")

    session["history"].append({"role": "user", "content": req.customer_message})
    result = get_agent_response(session["history"])
    session["history"].append({"role": "assistant", "content": result["reply"]})

    if result["end_call"]:
        session["status"] = "ended"

    return {
        "call_id": req.call_id,
        "agent_message": result["reply"],
        "end_call": result["end_call"],
        "status": session["status"]
    }

@app.post("/call/end")
def end_call(req: EndCallRequest):
    if req.call_id not in sessions:
        raise HTTPException(status_code=404, detail="Call session not found")

    session = sessions[req.call_id]
    session["status"] = "ended"

    try:
        result = generate_call_result(session["history"])
    except Exception as e:
        result = {
            "summary": f"Error generating result: {e}",
            "outcome": "unknown",
            "sentiment": "neutral",
            "next_steps": "Check backend logs.",
            "key_points": []
        }

    return {
        "call_id": req.call_id,
        "result": result,
        "status": "ended"
    }

@app.get("/call/{call_id}")
def get_call(call_id: str):
    if call_id not in sessions:
        raise HTTPException(status_code=404, detail="Call session not found")

    session = sessions[call_id]
    history = [m for m in session["history"] if m["role"] != "system"]

    return {
        "call_id": call_id,
        "customer_name": session["customer_name"],
        "status": session["status"],
        "history": history
    }
