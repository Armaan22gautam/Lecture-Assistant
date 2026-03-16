"""
Streamlit frontend for the Lecture Assistant.

Features:
- Auto-start FastAPI backend on launch
- File upload (.wav, .mp3, .mp4, .ogg, .m4a)
- Generate notes with pipeline status
- Structured notes display with topics, summaries, keywords
- Download notes as .docx
- Interactive Q&A chat (RAG-powered)
- Professional dark blue UI theme

Run:
    streamlit run app.py
"""

import subprocess
import sys
import time
import requests
import streamlit as st

# ═══════════════════════════════════════════════════════════════════════════════
#  Configuration
# ═══════════════════════════════════════════════════════════════════════════════

BACKEND_URL = "http://127.0.0.1:8000"
SUPPORTED_TYPES = ["wav", "mp3", "mp4", "ogg", "m4a"]


# ═══════════════════════════════════════════════════════════════════════════════
#  Auto-start backend
# ═══════════════════════════════════════════════════════════════════════════════

def is_backend_running() -> bool:
    """Check if the FastAPI backend is responding."""
    try:
        r = requests.get(f"{BACKEND_URL}/health", timeout=2)
        return r.status_code == 200
    except Exception:
        return False


def start_backend():
    """Launch main.py as a background process."""
    if is_backend_running():
        return True

    with st.spinner("🚀 Starting backend server..."):
        try:
            # Create a log file for backend errors
            log_file = open("backend_errors.log", "w")
            subprocess.Popen(
                [sys.executable, "main.py"],
                stdout=log_file,
                stderr=log_file,
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
            )
        except Exception as e:
            st.error(f"Failed to start backend: {e}")
            return False

        # Wait for backend to become available
        for _ in range(60): # Increased from 30 to 60
            time.sleep(1)
            if is_backend_running():
                return True

    st.error("Backend did not start within 60 seconds. Check backend_errors.log for details.")
    return False


# ═══════════════════════════════════════════════════════════════════════════════
#  Custom CSS
# ═══════════════════════════════════════════════════════════════════════════════

def inject_custom_css():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    * { font-family: 'Inter', sans-serif; }

    /* ── Main layout ─────────────────────────────────────── */
    .main .block-container {
        max-width: 900px;
        padding-top: 2rem;
    }

    /* ── Header banner ───────────────────────────────────── */
    .hero-banner {
        background: linear-gradient(135deg, #0D47A1 0%, #1565C0 40%, #1E88E5 70%, #42A5F5 100%);
        border-radius: 16px;
        padding: 2.5rem 2rem;
        margin-bottom: 2rem;
        text-align: center;
        box-shadow: 0 8px 32px rgba(13, 71, 161, 0.35);
        position: relative;
        overflow: hidden;
    }
    .hero-banner::before {
        content: '';
        position: absolute;
        top: -50%;
        left: -50%;
        width: 200%;
        height: 200%;
        background: radial-gradient(circle, rgba(255,255,255,0.05) 0%, transparent 60%);
        animation: shimmer 8s ease-in-out infinite;
    }
    @keyframes shimmer {
        0%, 100% { transform: rotate(0deg); }
        50% { transform: rotate(180deg); }
    }
    .hero-banner h1 {
        color: #FFFFFF;
        font-size: 2.2rem;
        font-weight: 700;
        margin: 0 0 0.5rem 0;
        position: relative;
        text-shadow: 0 2px 4px rgba(0,0,0,0.2);
    }
    .hero-banner p {
        color: #BBDEFB;
        font-size: 1rem;
        margin: 0;
        position: relative;
    }

    /* ── Cards ────────────────────────────────────────────── */
    .topic-card {
        background: linear-gradient(145deg, #132F4C 0%, #1A3A5C 100%);
        border: 1px solid rgba(79, 195, 247, 0.15);
        border-radius: 12px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        transition: all 0.3s ease;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
    }
    .topic-card:hover {
        border-color: rgba(79, 195, 247, 0.4);
        box-shadow: 0 6px 25px rgba(0, 0, 0, 0.3);
        transform: translateY(-2px);
    }
    .topic-title {
        color: #4FC3F7;
        font-size: 1.2rem;
        font-weight: 600;
        margin-bottom: 0.5rem;
    }
    .topic-desc {
        color: #90CAF9;
        font-size: 0.85rem;
        font-style: italic;
        margin-bottom: 0.75rem;
    }
    .topic-summary {
        color: #E3F2FD;
        font-size: 0.95rem;
        line-height: 1.6;
    }

    /* ── Keywords ─────────────────────────────────────────── */
    .keyword-container {
        display: flex;
        flex-wrap: wrap;
        gap: 0.4rem;
        margin-top: 0.75rem;
    }
    .keyword-tag {
        background: linear-gradient(135deg, #0D47A1, #1565C0);
        color: #BBDEFB;
        padding: 0.25rem 0.7rem;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 500;
        border: 1px solid rgba(79, 195, 247, 0.2);
        transition: all 0.2s ease;
    }
    .keyword-tag:hover {
        background: linear-gradient(135deg, #1565C0, #1E88E5);
        border-color: rgba(79, 195, 247, 0.5);
        transform: scale(1.05);
    }

    /* ── Stats row ────────────────────────────────────────── */
    .stats-row {
        display: flex;
        gap: 1rem;
        margin-bottom: 1.5rem;
    }
    .stat-card {
        flex: 1;
        background: linear-gradient(145deg, #132F4C, #1A3A5C);
        border: 1px solid rgba(79, 195, 247, 0.15);
        border-radius: 12px;
        padding: 1rem;
        text-align: center;
        transition: all 0.3s ease;
    }
    .stat-card:hover {
        border-color: rgba(79, 195, 247, 0.4);
    }
    .stat-value {
        color: #4FC3F7;
        font-size: 1.8rem;
        font-weight: 700;
    }
    .stat-label {
        color: #90CAF9;
        font-size: 0.8rem;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }

    /* ── Status indicator ─────────────────────────────────── */
    .status-ok {
        color: #66BB6A;
        font-weight: 600;
    }
    .status-off {
        color: #EF5350;
        font-weight: 600;
    }

    /* ── Chat ─────────────────────────────────────────────── */
    .chat-msg-user {
        background: linear-gradient(135deg, #1565C0, #1E88E5);
        color: #FFFFFF;
        padding: 0.75rem 1rem;
        border-radius: 12px 12px 4px 12px;
        margin: 0.5rem 0;
        max-width: 80%;
        margin-left: auto;
    }
    .chat-msg-ai {
        background: linear-gradient(145deg, #132F4C, #1A3A5C);
        color: #E3F2FD;
        padding: 0.75rem 1rem;
        border-radius: 12px 12px 12px 4px;
        margin: 0.5rem 0;
        max-width: 80%;
        border: 1px solid rgba(79, 195, 247, 0.15);
    }

    /* ── Buttons ──────────────────────────────────────────── */
    .stButton > button {
        background: linear-gradient(135deg, #1565C0, #1E88E5) !important;
        color: white !important;
        border: none !important;
        border-radius: 8px !important;
        padding: 0.5rem 1.5rem !important;
        font-weight: 600 !important;
        transition: all 0.3s ease !important;
        box-shadow: 0 4px 15px rgba(21, 101, 192, 0.3) !important;
    }
    .stButton > button:hover {
        background: linear-gradient(135deg, #1E88E5, #42A5F5) !important;
        box-shadow: 0 6px 20px rgba(21, 101, 192, 0.5) !important;
        transform: translateY(-1px) !important;
    }

    /* ── File uploader ───────────────────────────────────── */
    .stFileUploader {
        border: 2px dashed rgba(79, 195, 247, 0.3) !important;
        border-radius: 12px !important;
        padding: 1rem !important;
    }

    /* ── Sidebar ─────────────────────────────────────────── */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #071525 0%, #0A1929 100%) !important;
    }

    /* ── Expander ─────────────────────────────────────────── */
    .streamlit-expanderHeader {
        background: #132F4C !important;
        border-radius: 8px !important;
    }

    /* ── Scrollbar ────────────────────────────────────────── */
    ::-webkit-scrollbar { width: 6px; }
    ::-webkit-scrollbar-track { background: #0A1929; }
    ::-webkit-scrollbar-thumb { background: #1565C0; border-radius: 3px; }
    ::-webkit-scrollbar-thumb:hover { background: #1E88E5; }
    </style>
    """, unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  UI Components
# ═══════════════════════════════════════════════════════════════════════════════

def render_hero():
    st.markdown("""
    <div class="hero-banner">
        <h1>🎓 Lecture Assistant</h1>
        <p>Transform any lecture recording into structured notes with AI-powered intelligence</p>
    </div>
    """, unsafe_allow_html=True)


def render_stats(notes: dict):
    topics = notes.get("topics", [])
    total_kw = notes.get("total_keywords", sum(len(t.get("keywords", [])) for t in topics))
    transcript = notes.get("full_transcript", "")
    word_count = len(transcript.split())

    st.markdown(f"""
    <div class="stats-row">
        <div class="stat-card">
            <div class="stat-value">{len(topics)}</div>
            <div class="stat-label">Topics Detected</div>
        </div>
        <div class="stat-card">
            <div class="stat-value">{total_kw}</div>
            <div class="stat-label">Keywords Extracted</div>
        </div>
        <div class="stat-card">
            <div class="stat-value">{word_count:,}</div>
            <div class="stat-label">Words Transcribed</div>
        </div>
    </div>
    """, unsafe_allow_html=True)


def render_topic_card(index: int, topic: dict):
    keywords_html = ""
    if topic.get("keywords"):
        tags = "".join(f'<span class="keyword-tag">{kw}</span>' for kw in topic["keywords"])
        keywords_html = f'<div class="keyword-container">{tags}</div>'

    desc_html = ""
    if topic.get("description"):
        desc_html = f'<div class="topic-desc">{topic["description"]}</div>'

    summary = topic.get("summary", "No summary available.")
    # Truncate long summaries for display
    display_summary = summary

    st.markdown(f"""
    <div class="topic-card">
        <div class="topic-title">📌 {index}. {topic['name']}</div>
        {desc_html}
        <div class="topic-summary">{display_summary}</div>
        {keywords_html}
    </div>
    """, unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  Main App
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    st.set_page_config(
        page_title="Lecture Assistant",
        page_icon="🎓",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    inject_custom_css()

    # Initialize session state
    if "notes" not in st.session_state:
        st.session_state.notes = None
    if "lecture_id" not in st.session_state:
        st.session_state.lecture_id = None
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    if "backend_started" not in st.session_state:
        st.session_state.backend_started = False

    # Auto-start backend
    if not st.session_state.backend_started:
        st.session_state.backend_started = start_backend()

    # ── Sidebar ─────────────────────────────────────────────────────────────
    with st.sidebar:
        st.markdown("### ⚙️ System Status")

        if is_backend_running():
            st.markdown('<p class="status-ok">● Backend Online</p>', unsafe_allow_html=True)
        else:
            st.markdown('<p class="status-off">● Backend Offline</p>', unsafe_allow_html=True)
            if st.button("🔄 Restart Backend"):
                st.session_state.backend_started = start_backend()
                st.rerun()

        st.divider()

        st.markdown("### 📋 Active Sessions")
        try:
            r = requests.get(f"{BACKEND_URL}/sessions", timeout=5)
            if r.status_code == 200:
                session_list = r.json()
                if session_list:
                    for s in session_list:
                        with st.container():
                            st.markdown(f"**{s['title'][:40]}**")
                            st.caption(f"📁 {s['filename']} • {s['topic_count']} topics")
                            if st.button(f"Load", key=f"load_{s['lecture_id']}"):
                                st.session_state.lecture_id = s["lecture_id"]
                                st.rerun()
                else:
                    st.caption("No sessions yet. Upload a lecture!")
        except Exception:
            st.caption("Cannot reach backend")

        st.divider()

        st.markdown("### 📌 Supported Formats")
        st.markdown("`.wav` `.mp3` `.mp4` `.ogg` `.m4a`")

        st.divider()
        st.markdown(
            '<div style="text-align:center; color:#546E7A; font-size:0.75rem;">'
            'Powered by Mistral AI • LangGraph • ChromaDB'
            '</div>',
            unsafe_allow_html=True,
        )

    # ── Main Area ───────────────────────────────────────────────────────────
    render_hero()

    # Upload & Process Tab vs Notes & Chat Tab
    tab_upload, tab_notes, tab_chat = st.tabs(["📤 Upload & Process", "📝 Notes", "💬 Q&A Chat"])

    # ── Upload & Process ────────────────────────────────────────────────────
    with tab_upload:
        st.markdown("### Upload a Lecture Recording")
        st.markdown("Upload an audio or video file and let AI generate structured notes automatically.")

        uploaded_file = st.file_uploader(
            "Choose an audio/video file",
            type=SUPPORTED_TYPES,
            help="Supported formats: WAV, MP3, MP4, OGG, M4A",
            key="file_uploader",
        )

        if uploaded_file is not None:
            col1, col2 = st.columns([3, 1])
            with col1:
                st.markdown(f"**📁 File:** {uploaded_file.name}")
                size_mb = uploaded_file.size / (1024 * 1024)
                st.markdown(f"**📦 Size:** {size_mb:.1f} MB")

            with col2:
                generate_btn = st.button("🚀 Generate Notes", type="primary", use_container_width=True)

            if generate_btn:
                if not is_backend_running():
                    st.error("❌ Backend is not running. Please start it from the sidebar.")
                else:
                    with st.status("🔄 Processing lecture...", expanded=True) as status:
                        st.write("📤 Uploading file to backend...")
                        try:
                            files = {"file": (uploaded_file.name, uploaded_file.getvalue(), "application/octet-stream")}
                            st.write("🎙️ Transcribing audio...")
                            st.write("🧠 Running AI pipeline (this may take a few minutes)...")

                            response = requests.post(
                                f"{BACKEND_URL}/process-lecture",
                                files=files,
                                timeout=600,  # 10 min timeout for large files
                            )

                            if response.status_code == 200:
                                data = response.json()
                                st.session_state.notes = data["notes"]
                                st.session_state.lecture_id = data["lecture_id"]
                                st.session_state.chat_history = []
                                status.update(label="✅ Notes generated successfully!", state="complete")
                                st.balloons()
                            else:
                                error_detail = response.json().get("detail", "Unknown error")
                                status.update(label="❌ Processing failed", state="error")
                                st.error(f"Error: {error_detail}")

                        except requests.exceptions.Timeout:
                            status.update(label="❌ Request timed out", state="error")
                            st.error("The request timed out. Try a shorter audio file.")
                        except Exception as e:
                            status.update(label="❌ Processing failed", state="error")
                            st.error(f"Error: {e}")

    # ── Notes Display ───────────────────────────────────────────────────────
    with tab_notes:
        if st.session_state.notes is not None:
            notes = st.session_state.notes

            # Title
            st.markdown(f"## 📖 {notes.get('title', 'Lecture Notes')}")

            # Stats
            render_stats(notes)

            # Download button
            if st.session_state.lecture_id:
                col_dl, col_space = st.columns([1, 3])
                with col_dl:
                    try:
                        dl_response = requests.get(
                            f"{BACKEND_URL}/download-notes/{st.session_state.lecture_id}",
                            timeout=30,
                        )
                        if dl_response.status_code == 200:
                            st.download_button(
                                label="📥 Download DOCX",
                                data=dl_response.content,
                                file_name=f"lecture_notes_{st.session_state.lecture_id}.docx",
                                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                                type="primary",
                            )
                    except Exception:
                        st.caption("Download unavailable")

            st.divider()

            # Topics
            topics = notes.get("topics", [])
            for i, topic in enumerate(topics, 1):
                render_topic_card(i, topic)

            # Full Transcript (collapsible)
            with st.expander("📜 Full Transcript", expanded=False):
                transcript = notes.get("full_transcript", "No transcript available.")
                st.markdown(
                    f'<div style="color:#B0BEC5; font-size:0.9rem; line-height:1.7;">{transcript}</div>',
                    unsafe_allow_html=True,
                )
        else:
            st.markdown(
                '<div style="text-align:center; padding:3rem; color:#546E7A;">'
                '<p style="font-size:3rem;">📤</p>'
                '<p style="font-size:1.1rem;">No notes yet — upload a lecture to get started!</p>'
                '</div>',
                unsafe_allow_html=True,
            )

    # ── Q&A Chat ────────────────────────────────────────────────────────────
    with tab_chat:
        if st.session_state.lecture_id is not None:
            st.markdown("### 💬 Ask Questions About Your Lecture")
            st.caption("Powered by RAG — answers are grounded in your actual lecture content.")

            # Chat history display
            chat_container = st.container()
            with chat_container:
                for msg in st.session_state.chat_history:
                    if msg["role"] == "user":
                        with st.chat_message("user", avatar="👤"):
                            st.markdown(msg["content"])
                    else:
                        with st.chat_message("assistant", avatar="🤖"):
                            st.markdown(msg["content"])
                            if msg.get("sources"):
                                with st.expander("📚 Sources", expanded=False):
                                    for j, src in enumerate(msg["sources"], 1):
                                        st.caption(f"**Source {j}:** {src}")

            # Chat input
            question = st.chat_input("Ask anything about the lecture...", key="chat_input")
            if question:
                # Add user message
                st.session_state.chat_history.append({"role": "user", "content": question})

                with st.chat_message("user", avatar="👤"):
                    st.markdown(question)

                with st.chat_message("assistant", avatar="🤖"):
                    with st.spinner("Thinking..."):
                        try:
                            response = requests.post(
                                f"{BACKEND_URL}/chat",
                                json={
                                    "lecture_id": st.session_state.lecture_id,
                                    "question": question,
                                },
                                timeout=60,
                            )
                            if response.status_code == 200:
                                data = response.json()
                                answer = data["answer"]
                                sources = data.get("sources", [])

                                st.markdown(answer)
                                if sources:
                                    with st.expander("📚 Sources", expanded=False):
                                        for j, src in enumerate(sources, 1):
                                            st.caption(f"**Source {j}:** {src}")

                                st.session_state.chat_history.append({
                                    "role": "assistant",
                                    "content": answer,
                                    "sources": sources,
                                })
                            else:
                                error = response.json().get("detail", "Unknown error")
                                st.error(f"Error: {error}")
                        except Exception as e:
                            st.error(f"Chat error: {e}")
        else:
            st.markdown(
                '<div style="text-align:center; padding:3rem; color:#546E7A;">'
                '<p style="font-size:3rem;">💬</p>'
                '<p style="font-size:1.1rem;">Process a lecture first to start chatting!</p>'
                '</div>',
                unsafe_allow_html=True,
            )


if __name__ == "__main__":
    main()
