from html import escape
import hashlib
from pathlib import Path
import tempfile

import streamlit as st
from dotenv import load_dotenv

load_dotenv()


st.set_page_config(
    page_title="AI Video Assistant",
    page_icon="video",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=JetBrains+Mono:wght@300;400;500&display=swap');

:root {
    --bg: #0a0a0f;
    --surface: #111118;
    --surface-2: #1a1a25;
    --border: #2a2a3a;
    --accent: #7c3aed;
    --accent-glow: #9f67ff;
    --accent-2: #06b6d4;
    --text: #e8e8f0;
    --text-muted: #9a9ab8;
    --success: #10b981;
    --danger: #ef4444;
}

html, body, [class*="css"] {
    font-family: 'JetBrains Mono', monospace;
    background-color: var(--bg) !important;
    color: var(--text) !important;
}

.stApp {
    background: var(--bg) !important;
}

.stApp::before {
    content: '';
    position: fixed;
    inset: 0;
    background-image:
        linear-gradient(rgba(124, 58, 237, 0.03) 1px, transparent 1px),
        linear-gradient(90deg, rgba(124, 58, 237, 0.03) 1px, transparent 1px);
    background-size: 40px 40px;
    pointer-events: none;
    z-index: 0;
}

[data-testid="stSidebar"] {
    background: var(--surface) !important;
    border-right: 1px solid var(--border) !important;
}

[data-testid="stSidebar"] * {
    color: var(--text) !important;
}

h1, h2, h3, h4, h5, h6 {
    font-family: 'Syne', sans-serif !important;
    color: var(--text) !important;
}

.hero-title {
    font-family: 'Syne', sans-serif;
    font-size: clamp(2rem, 5vw, 3.5rem);
    font-weight: 800;
    line-height: 1.1;
    margin: 0;
    background: linear-gradient(135deg, #ffffff 0%, var(--accent-glow) 50%, var(--accent-2) 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}

.hero-sub {
    font-size: 0.8rem;
    color: var(--text-muted);
    letter-spacing: 0.12em;
    text-transform: uppercase;
    margin-top: 0.5rem;
}

.card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 1.4rem;
    margin-bottom: 1rem;
    position: relative;
    overflow: hidden;
}

.card::before {
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    width: 3px;
    height: 100%;
    background: linear-gradient(180deg, var(--accent), var(--accent-2));
}

.card-title {
    font-family: 'Syne', sans-serif;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: var(--text-muted);
    margin-bottom: 0.75rem;
}

.card-content {
    font-size: 0.875rem;
    line-height: 1.7;
    color: var(--text);
    white-space: pre-wrap;
}

.badge {
    display: inline-block;
    padding: 0.2rem 0.6rem;
    border-radius: 4px;
    font-size: 0.65rem;
    font-weight: 600;
    letter-spacing: 0.1em;
    text-transform: uppercase;
}

.badge-purple { background: rgba(124,58,237,0.2); color: var(--accent-glow); border: 1px solid rgba(124,58,237,0.3); }
.badge-cyan { background: rgba(6,182,212,0.15); color: var(--accent-2); border: 1px solid rgba(6,182,212,0.3); }
.badge-green { background: rgba(16,185,129,0.15); color: var(--success); border: 1px solid rgba(16,185,129,0.3); }

.stTextInput input,
.stSelectbox > div > div,
.stFileUploader section {
    background: var(--surface-2) !important;
    border-color: var(--border) !important;
    color: var(--text) !important;
}

.stButton > button {
    background: linear-gradient(135deg, var(--accent), #5b21b6) !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    font-family: 'Syne', sans-serif !important;
    font-weight: 700 !important;
    letter-spacing: 0.03em !important;
    text-transform: uppercase !important;
}

.status-bar {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    padding: 0.75rem 1rem;
    background: var(--surface-2);
    border-radius: 8px;
    margin: 0.4rem 0;
    border: 1px solid var(--border);
    font-size: 0.8rem;
}

.status-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    flex-shrink: 0;
}

.dot-active { background: var(--accent-glow); box-shadow: 0 0 8px var(--accent-glow); animation: pulse 1.5s infinite; }
.dot-done { background: var(--success); }
.dot-pending { background: var(--border); }

@keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.4; }
}

.transcript-box {
    background: var(--surface-2);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 1.25rem;
    font-size: 0.82rem;
    line-height: 1.8;
    max-height: 300px;
    overflow-y: auto;
    color: var(--text-muted);
    white-space: pre-wrap;
    word-break: break-word;
}

.chat-message {
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 0.8rem 1rem;
    margin-bottom: 0.75rem;
    background: var(--surface-2);
}

hr {
    border: none !important;
    border-top: 1px solid var(--border) !important;
}

label {
    color: var(--text-muted) !important;
}
</style>
""",
    unsafe_allow_html=True,
)


PIPELINE_STEPS = [
    ("audio", "Audio Processing"),
    ("transcript", "Transcription"),
    ("title", "Title Generation"),
    ("summary", "Summarization"),
    ("extract", "Extraction"),
    ("rag", "RAG Engine"),
]


def init_state() -> None:
    defaults = {
        "result": None,
        "chat_history": [],
        "pipeline_done": False,
        "pipeline_steps": {},
    }
    for key, default in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = default


def step_status(key: str) -> str:
    state = st.session_state.pipeline_steps.get(key, "pending")
    if state == "active":
        return "dot-active"
    if state == "done":
        return "dot-done"
    return "dot-pending"


def render_step_bar(key: str, label: str) -> None:
    st.markdown(
        f"""
        <div class="status-bar">
            <div class="status-dot {step_status(key)}"></div>
            <span>{escape(label)}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_card(title: str, content: str) -> None:
    st.markdown(
        f"""
        <div class="card">
            <div class="card-title">{escape(title)}</div>
            <div class="card-content">{escape(content or "")}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def save_upload(uploaded_file) -> str:
    upload_dir = Path(tempfile.gettempdir()) / "video-agent-uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    target = upload_dir / uploaded_file.name
    target.write_bytes(uploaded_file.getbuffer())
    return str(target)


def set_step(key: str, state: str) -> None:
    st.session_state.pipeline_steps[key] = state


@st.cache_resource(show_spinner=False)
def get_cached_rag_chain(transcript_hash: str, transcript: str):
    from core.rag_engine import build_rag_chain

    return build_rag_chain(transcript)


def get_rag_chain(transcript: str):
    transcript_hash = hashlib.sha256(transcript.encode("utf-8")).hexdigest()
    return get_cached_rag_chain(transcript_hash, transcript)


def run_pipeline(source: str, language: str) -> dict:
    from core.extractor import extract_action_items, extract_key_decisions, extract_questions
    from core.summarizer import generate_title, summarize
    from core.transcriber import transcribe_all
    from utils.audio_processor import extract_youtube_transcript, is_url, process_input

    set_step("audio", "active")
    transcript = ""
    if is_url(source):
        set_step("transcript", "active")
        transcript = extract_youtube_transcript(source, language)
        if transcript:
            set_step("audio", "done")
            set_step("transcript", "done")

    if not transcript:
        chunks = process_input(source)
        set_step("audio", "done")

        set_step("transcript", "active")
        transcript = transcribe_all(chunks, language)
    set_step("transcript", "done")

    if not transcript.strip():
        raise RuntimeError("Transcription finished, but no text was produced.")

    set_step("title", "active")
    title = generate_title(transcript)
    set_step("title", "done")

    set_step("summary", "active")
    summary = summarize(transcript)
    set_step("summary", "done")

    set_step("extract", "active")
    action_items = extract_action_items(transcript)
    decisions = extract_key_decisions(transcript)
    questions = extract_questions(transcript)
    set_step("extract", "done")

    set_step("rag", "active")
    get_rag_chain(transcript)
    set_step("rag", "done")

    return {
        "title": title,
        "transcript": transcript,
        "summary": summary,
        "action_items": action_items,
        "key_decisions": decisions,
        "open_questions": questions,
    }


init_state()

with st.sidebar:
    st.markdown('<div class="hero-title" style="font-size:1.6rem">AI<br>Video</div>', unsafe_allow_html=True)
    st.markdown('<div class="hero-sub">Meeting Intelligence</div>', unsafe_allow_html=True)
    st.markdown("---")

    st.markdown('<span class="badge badge-purple">Input</span>', unsafe_allow_html=True)
    uploaded_file = st.file_uploader("Upload audio or video", type=["mp3", "mp4", "m4a", "wav", "webm", "mov", "avi", "mkv"])
    source_text = st.text_input("YouTube URL or local file path", placeholder="https://youtube.com/watch?v=... or D:\\path\\file.mp4")
    language = st.selectbox("Language", ["english", "hinglish"], index=0)
    run_btn = st.button("Analyse", use_container_width=True)

    if st.session_state.pipeline_steps:
        st.markdown("---")
        st.markdown('<span class="badge badge-green">Pipeline Status</span>', unsafe_allow_html=True)
        for step_key, step_label in PIPELINE_STEPS:
            render_step_bar(step_key, step_label)

st.markdown('<div class="hero-title">AI Video Assistant</div>', unsafe_allow_html=True)
st.markdown('<div class="hero-sub">Transcribe - Summarize - Chat with your meetings</div>', unsafe_allow_html=True)
st.markdown("---")

if run_btn:
    selected_source = source_text.strip()
    if uploaded_file is not None:
        selected_source = save_upload(uploaded_file)

    if not selected_source:
        st.error("Please upload a file or enter a YouTube URL/local file path.")
    else:
        st.session_state.result = None
        st.session_state.chat_history = []
        st.session_state.pipeline_done = False
        st.session_state.pipeline_steps = {}

        progress_placeholder = st.empty()
        try:
            progress_placeholder.info("Pipeline running. This can take a while for longer files.")
            st.session_state.result = run_pipeline(selected_source, language)
            st.session_state.pipeline_done = True
            progress_placeholder.success("Analysis complete.")
            st.rerun()
        except Exception as exc:
            for step_key, _ in PIPELINE_STEPS:
                if st.session_state.pipeline_steps.get(step_key) == "active":
                    st.session_state.pipeline_steps[step_key] = "pending"
            progress_placeholder.error(f"Error: {exc}")

result = st.session_state.result

if result:
    render_card("Session Title", result["title"])

    summary_col, transcript_col = st.columns([3, 2], gap="medium")
    with summary_col:
        render_card("Summary", result["summary"])
    with transcript_col:
        with st.expander("Full Transcript", expanded=False):
            st.markdown(
                f'<div class="transcript-box">{escape(result["transcript"])}</div>',
                unsafe_allow_html=True,
            )

    item_col, decision_col, question_col = st.columns(3, gap="medium")
    with item_col:
        render_card("Action Items", result["action_items"])
    with decision_col:
        render_card("Key Decisions", result["key_decisions"])
    with question_col:
        render_card("Open Questions", result["open_questions"])

    st.markdown("---")
    st.markdown("### Chat with your meeting")

    for message in st.session_state.chat_history:
        role = "You" if message["role"] == "user" else "Assistant"
        st.markdown(
            f'<div class="chat-message"><strong>{role}</strong><br>{escape(message["content"])}</div>',
            unsafe_allow_html=True,
        )

    chat_col, send_col = st.columns([5, 1], gap="small")
    with chat_col:
        user_input = st.text_input("Your question", placeholder="What were the main decisions made?", label_visibility="collapsed")
    with send_col:
        send_btn = st.button("Send", use_container_width=True)

    if send_btn and user_input.strip():
        with st.spinner("Thinking..."):
            from core.rag_engine import ask_question

            set_step("rag", "active")
            rag_chain = get_rag_chain(result["transcript"])
            set_step("rag", "done")
            answer = ask_question(rag_chain, user_input.strip())
        st.session_state.chat_history.append({"role": "user", "content": user_input.strip()})
        st.session_state.chat_history.append({"role": "assistant", "content": answer})
        st.rerun()

    if st.session_state.chat_history and st.button("Clear Chat", type="secondary"):
        st.session_state.chat_history = []
        st.rerun()
else:
    st.markdown(
        """
        <div style="display:flex;flex-direction:column;align-items:center;justify-content:center;padding:5rem 2rem;text-align:center">
            <div style="font-family:'Syne',sans-serif;font-size:1.5rem;font-weight:700;color:var(--text);margin-bottom:0.5rem">
                Ready to Analyse
            </div>
            <div style="color:var(--text-muted);font-size:0.85rem;max-width:440px;line-height:1.7">
                Upload a file, paste a YouTube URL, or enter a local file path in the sidebar.
            </div>
            <div style="margin-top:2rem;display:flex;gap:1rem;flex-wrap:wrap;justify-content:center">
                <span class="badge badge-purple">Transcription</span>
                <span class="badge badge-cyan">Summarization</span>
                <span class="badge badge-green">RAG Chat</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
