import streamlit as st
import requests

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Telecalling Agent — Dessex Technologies",
    page_icon="📞",
    layout="wide",
)

BASE_URL = "http://localhost:8000"

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:wght@300;400;600&display=swap');

html, body, [class*="css"] {
    font-family: 'IBM Plex Sans', sans-serif;
    background-color: #0a0e1a;
    color: #e2e8f0;
}
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding: 1.5rem 2rem; }

.top-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 14px 24px;
    background: #111827;
    border-bottom: 1px solid #1e2d40;
    border-radius: 8px;
    margin-bottom: 1.2rem;
}
.logo-text {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 13px;
    color: #00d4ff;
    letter-spacing: 2px;
    text-transform: uppercase;
}
.status-live { font-family: 'IBM Plex Mono', monospace; font-size: 12px; color: #00ff88; }
.status-idle { font-family: 'IBM Plex Mono', monospace; font-size: 12px; color: #64748b; }
.dot-live { width:8px; height:8px; border-radius:50%; background:#00ff88;
            box-shadow:0 0 8px #00ff88; display:inline-block; margin-right:6px; }
.dot-idle { width:8px; height:8px; border-radius:50%; background:#64748b;
            display:inline-block; margin-right:6px; }

.panel-title {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 11px;
    color: #00d4ff;
    letter-spacing: 2px;
    text-transform: uppercase;
    margin-bottom: 10px;
}

.bubble-agent {
    background: #1a3a4a;
    border: 1px solid #2a4a5a;
    border-left: 3px solid #00d4ff;
    border-radius: 12px;
    padding: 12px 16px;
    margin-bottom: 10px;
    max-width: 85%;
    font-size: 14px;
    line-height: 1.6;
    color: #f0f8ff;
}
.bubble-customer {
    background: #2a3040;
    border: 1px solid #3a4050;
    border-right: 3px solid #00ff88;
    border-radius: 12px;
    padding: 12px 16px;
    margin-bottom: 10px;
    margin-left: auto;
    max-width: 85%;
    font-size: 14px;
    line-height: 1.6;
    color: #f0f8ff;
}
.speaker-label {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 11px;
    opacity: 0.6;
    margin-bottom: 4px;
}
.call-ended-note {
    font-style: italic;
    opacity: 0.6;
    font-size: 13px;
    text-align: center;
    padding: 8px;
    color: #ff4d6d;
}

.result-card {
    background: #111827;
    border: 1px solid #1e2d40;
    border-radius: 8px;
    padding: 14px;
    margin-bottom: 10px;
}
.result-label {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 10px;
    color: #64748b;
    text-transform: uppercase;
    letter-spacing: 1.5px;
    margin-bottom: 6px;
}
.result-value { font-size: 13px; line-height: 1.6; color: #e2e8f0; }

.badge {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 20px;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 12px;
    font-weight: 600;
}
.badge-positive { background:#002a1a; color:#00ff88; border:1px solid #00ff88; }
.badge-neutral  { background:#1a1a00; color:#ffd700; border:1px solid #ffd700; }
.badge-negative { background:#2a0010; color:#ff4d6d; border:1px solid #ff4d6d; }
.badge-outcome  { background:#001a2a; color:#00d4ff; border:1px solid #00d4ff; }

.key-point {
    font-size: 12px;
    color: #e2e8f0;
    padding: 4px 0 4px 12px;
    border-left: 2px solid #00d4ff;
    margin-bottom: 6px;
    opacity: 0.85;
}

.stTextInput > div > div > input,
.stTextArea > div > div > textarea {
    background: #0a0e1a !important;
    border: 1px solid #1e2d40 !important;
    color: #e2e8f0 !important;
    font-family: 'IBM Plex Sans', sans-serif !important;
    border-radius: 6px !important;
}
.stTextInput > div > div > input:focus,
.stTextArea > div > div > textarea:focus {
    border-color: #00d4ff !important;
    box-shadow: none !important;
}
.stButton > button {
    border-radius: 6px !important;
    font-family: 'IBM Plex Sans', sans-serif !important;
    font-weight: 600 !important;
}
div[data-testid="column"] .stButton > button { width: 100%; }

[data-testid="stVerticalBlockBorderWrapper"] {
    background: #151c2c !important;
    border: 1px solid #2a3a4a !important;
    border-radius: 10px !important;
}
</style>
""", unsafe_allow_html=True)

# ── Session state init ────────────────────────────────────────────────────────
defaults = {
    "call_id": None,
    "call_active": False,
    "chat_history": [],
    "call_result": None,
    "call_ended": False,
    "input_version": 0,  # bumped on every send to force input field to clear
}
for key, val in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = val

# ── Scenario presets ──────────────────────────────────────────────────────────
SCENARIOS = {
    "💳 EMI Payment Reminder": {
        "name": "Md Enayat",
        "number": "9876543210",
        "context": (
            "Enayat has an overdue EMI of ₹8,500 for his personal loan (Loan ID: DX-4421). "
            "The payment was due 10 days ago. Call him politely to remind him about the overdue "
            "amount and request payment. Offer a 2-day extension if needed. "
            "If he promises to pay, note the date."
        ),
    },
    "📅 Appointment Booking": {
        "name": "Shubhojit Nandy",
        "number": "9845001122",
        "context": (
            "Shubhojit had requested a callback from our sales team about our enterprise CRM software package. "
            "Call him to schedule a product demo appointment this week. "
            "Available slots are Tuesday 3PM and Thursday 11AM. "
            "Confirm his availability and book the slot."
        ),
    },
    "📈 Sales Follow-up": {
        "name": "Prithvi Raj Gupta",
        "number": "9001234567",
        "context": (
            "Prithvi downloaded our AI automation brochure from the website 3 days ago but hasn't responded "
            "to our email. Call him as a friendly follow-up to understand if he's interested in our AI "
            "telecalling solution for his business. "
            "Try to qualify his interest and schedule a demo if interested."
        ),
    },
}

# ── API helpers ───────────────────────────────────────────────────────────────
def api_start(name, number, context):
    return requests.post(f"{BASE_URL}/call/start", json={
        "customer_name": name,
        "customer_number": number,
        "call_context": context,
    }, timeout=30).json()

def api_turn(call_id, message):
    return requests.post(f"{BASE_URL}/call/turn", json={
        "call_id": call_id,
        "customer_message": message,
    }, timeout=30).json()

def api_end(call_id):
    return requests.post(f"{BASE_URL}/call/end", json={
        "call_id": call_id,
    }, timeout=30).json()

def fetch_result(call_id):
    """Calls /call/end and returns the result dict, or None on failure."""
    try:
        res = api_end(call_id)
        return res.get("result") or None
    except Exception as e:
        st.error(f"Could not fetch call result: {e}")
        return None

# ── Result renderer ───────────────────────────────────────────────────────────
def render_result(result):
    sentiment = result.get("sentiment", "neutral")
    badge_cls = (
        f"badge-{sentiment}"
        if sentiment in ("positive", "neutral", "negative")
        else "badge-neutral"
    )
    st.markdown(f"""
    <div class="result-card">
        <div class="result-label">Summary</div>
        <div class="result-value">{result.get("summary", "—")}</div>
    </div>
    <div class="result-card">
        <div class="result-label">Outcome</div>
        <span class="badge badge-outcome">{result.get("outcome", "—")}</span>
    </div>
    <div class="result-card">
        <div class="result-label">Sentiment</div>
        <span class="badge {badge_cls}">{result.get("sentiment", "—")}</span>
    </div>
    <div class="result-card">
        <div class="result-label">Next Steps</div>
        <div class="result-value">{result.get("next_steps", "—")}</div>
    </div>
    """, unsafe_allow_html=True)
    key_points = result.get("key_points", [])
    if key_points:
        pts = "".join(f'<div class="key-point">{p}</div>' for p in key_points)
        st.markdown(
            f'<div class="result-card"><div class="result-label">Key Points</div>{pts}</div>',
            unsafe_allow_html=True,
        )

# ── Safety net — BEFORE columns so right panel always has data ────────────────
if (
    st.session_state.call_ended
    and not st.session_state.call_result
    and st.session_state.call_id
):
    result = fetch_result(st.session_state.call_id)
    if result:
        st.session_state.call_result = result
        st.rerun()

# ── Top header ────────────────────────────────────────────────────────────────
live = st.session_state.call_active
status_html = (
    '<span class="status-live"><span class="dot-live"></span>LIVE</span>'
    if live else
    '<span class="status-idle"><span class="dot-idle"></span>IDLE</span>'
)
st.markdown(f"""
<div class="top-header">
    <span class="logo-text">⬡ Dessex Technologies — AI Telecalling Agent</span>
    {status_html}
</div>
""", unsafe_allow_html=True)

# ── Three-column layout ───────────────────────────────────────────────────────
left, mid, right = st.columns([1.1, 2.2, 1.0])

# ════════════════════════════════════════════════════════
# LEFT PANEL — Call Setup
# ════════════════════════════════════════════════════════
with left:
    st.markdown('<div class="panel-title">Quick Scenarios</div>', unsafe_allow_html=True)
    for label, data in SCENARIOS.items():
        if st.button(label, key=f"sc_{label}", use_container_width=True):
            st.session_state["_preset_name"]    = data["name"]
            st.session_state["_preset_number"]  = data["number"]
            st.session_state["_preset_context"] = data["context"]
            st.rerun()

    st.divider()
    st.markdown('<div class="panel-title">Call Setup</div>', unsafe_allow_html=True)

    customer_name = st.text_input(
        "CUSTOMER NAME",
        value=st.session_state.get("_preset_name", ""),
        placeholder="e.g. Md Enayat",
        key="input_name",
    )
    customer_number = st.text_input(
        "MOBILE NUMBER",
        value=st.session_state.get("_preset_number", ""),
        placeholder="e.g. 9876543210",
        key="input_number",
    )
    call_context = st.text_area(
        "CALL CONTEXT / BRIEFING",
        value=st.session_state.get("_preset_context", ""),
        placeholder="Describe the purpose of this call...",
        height=140,
        key="input_context",
    )

    if st.button(
        "▶ Start Call",
        disabled=st.session_state.call_active,
        use_container_width=True,
        type="primary",
        key="btn_start",
    ):
        if not customer_name or not call_context:
            st.warning("Please enter customer name and call context.")
        else:
            with st.spinner("Connecting…"):
                try:
                    data = api_start(customer_name, customer_number, call_context)
                    st.session_state.call_id      = data["call_id"]
                    st.session_state.call_active  = True
                    st.session_state.call_ended   = False
                    st.session_state.call_result  = None
                    st.session_state.input_version += 1
                    st.session_state.chat_history = [
                        {"role": "agent", "text": data["agent_message"]}
                    ]
                    if data.get("end_call"):
                        st.session_state.call_active = False
                        st.session_state.call_ended  = True
                        st.session_state.chat_history.append(
                            {"role": "system", "text": "— Call ended —"}
                        )
                        result = fetch_result(data["call_id"])
                        if result:
                            st.session_state.call_result = result
                    st.rerun()
                except Exception as e:
                    st.error(
                        f"Cannot connect to backend.\n\n"
                        f"Run: `uvicorn main:app --reload`\n\n{e}"
                    )

# ════════════════════════════════════════════════════════
# MIDDLE PANEL — Live Chat
# ════════════════════════════════════════════════════════
with mid:
    st.markdown('<div class="panel-title">Live Conversation</div>', unsafe_allow_html=True)

    chat_container = st.container(height=480, border=True)
    with chat_container:
        if not st.session_state.chat_history:
            st.markdown("""
            <div style="text-align:center;color:#64748b;margin-top:80px;">
                <div style="font-size:48px;margin-bottom:12px;">📞</div>
                <p style="font-size:14px;">Set up a call on the left<br/>and click Start Call to begin</p>
            </div>""", unsafe_allow_html=True)
        else:
            for msg in st.session_state.chat_history:
                if msg["role"] == "agent":
                    st.markdown(f"""
                    <div class="bubble-agent">
                        <div class="speaker-label">🤖 PRIYA (AI AGENT)</div>
                        {msg["text"]}
                    </div>""", unsafe_allow_html=True)
                elif msg["role"] == "customer":
                    st.markdown(f"""
                    <div class="bubble-customer">
                        <div class="speaker-label">👤 CUSTOMER</div>
                        {msg["text"]}
                    </div>""", unsafe_allow_html=True)
                elif msg["role"] == "system":
                    st.markdown(
                        f'<div class="call-ended-note">{msg["text"]}</div>',
                        unsafe_allow_html=True,
                    )

    # Input row — key includes input_version so a new widget is created on
    # every send, which is the only reliable way to clear a Streamlit text_input
    inp_col, send_col, end_col = st.columns([4, 1, 1])
    with inp_col:
        customer_reply = st.text_input(
            "reply",
            label_visibility="collapsed",
            placeholder="Type customer's reply here…",
            disabled=not st.session_state.call_active,
            key=f"customer_input_{st.session_state.input_version}",
        )
    with send_col:
        send_clicked = st.button(
            "Send",
            disabled=not st.session_state.call_active,
            use_container_width=True,
            key="btn_send",
        )
    with end_col:
        end_clicked = st.button(
            "End Call",
            disabled=not st.session_state.call_active,
            use_container_width=True,
            key="btn_end",
        )

    # ── Send ─────────────────────────────────────────────────────────────────
    if send_clicked and st.session_state.call_active and customer_reply.strip():
        msg_text = customer_reply.strip()
        st.session_state.chat_history.append({"role": "customer", "text": msg_text})
        # Bump version BEFORE rerun so the input renders empty immediately
        st.session_state.input_version += 1

        with st.spinner("Priya is thinking…"):
            try:
                data = api_turn(st.session_state.call_id, msg_text)
                st.session_state.chat_history.append(
                    {"role": "agent", "text": data["agent_message"]}
                )
                if data.get("end_call") or data.get("status") == "ended":
                    st.session_state.call_active = False
                    st.session_state.call_ended  = True
                    st.session_state.chat_history.append(
                        {"role": "system", "text": "— Call ended —"}
                    )
                    result = fetch_result(st.session_state.call_id)
                    if result:
                        st.session_state.call_result = result
            except Exception as e:
                st.error(f"Error sending message: {e}")
        st.rerun()

    # ── Manual End Call ───────────────────────────────────────────────────────
    if end_clicked and st.session_state.call_active:
        call_id_snap = st.session_state.call_id  # snapshot before state mutates
        st.session_state.call_active  = False
        st.session_state.call_ended   = True
        st.session_state.input_version += 1
        st.session_state.chat_history.append({"role": "system", "text": "— Call ended —"})
        with st.spinner("Generating call report…"):
            result = fetch_result(call_id_snap)
            if result:
                st.session_state.call_result = result
        st.rerun()

# ════════════════════════════════════════════════════════
# RIGHT PANEL — Call Result
# ════════════════════════════════════════════════════════
with right:
    st.markdown('<div class="panel-title">Call Result</div>', unsafe_allow_html=True)
    if st.session_state.call_result:
        render_result(st.session_state.call_result)
    else:
        st.markdown(
            '<p style="font-family:\'IBM Plex Mono\',monospace;font-size:13px;color:#64748b;">'
            "Results will appear here after the call ends.</p>",
            unsafe_allow_html=True,
        )