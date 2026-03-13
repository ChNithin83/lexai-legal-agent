import streamlit as st
import anthropic
import pdfplumber
import io
from export_utils import export_to_pdf, export_to_word

# ─── Page Config ────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="LexAI – Legal Document Agent",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@400;700&family=DM+Sans:wght@300;400;500&display=swap');

  html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
  }

  .main-title {
    font-family: 'Playfair Display', serif;
    font-size: 2.8rem;
    font-weight: 700;
    color: #1a1a2e;
    letter-spacing: -0.5px;
    margin-bottom: 0;
  }

  .subtitle {
    font-size: 1rem;
    color: #6b7280;
    margin-top: 0.2rem;
    margin-bottom: 2rem;
  }

  .risk-high {
    background: #fee2e2;
    border-left: 4px solid #ef4444;
    padding: 12px 16px;
    border-radius: 6px;
    margin: 8px 0;
    font-size: 0.9rem;
  }

  .risk-medium {
    background: #fef9c3;
    border-left: 4px solid #eab308;
    padding: 12px 16px;
    border-radius: 6px;
    margin: 8px 0;
    font-size: 0.9rem;
  }

  .risk-safe {
    background: #dcfce7;
    border-left: 4px solid #22c55e;
    padding: 12px 16px;
    border-radius: 6px;
    margin: 8px 0;
    font-size: 0.9rem;
  }

  .chat-user {
    background: #1a1a2e;
    color: white;
    padding: 12px 16px;
    border-radius: 12px 12px 4px 12px;
    margin: 8px 0;
    max-width: 75%;
    margin-left: auto;
    font-size: 0.95rem;
  }

  .chat-assistant {
    background: #f8f9ff;
    border: 1px solid #e5e7eb;
    padding: 12px 16px;
    border-radius: 12px 12px 12px 4px;
    margin: 8px 0;
    max-width: 80%;
    font-size: 0.95rem;
    color: #1f2937;
  }

  .stButton > button {
    background: #1a1a2e;
    color: white;
    border: none;
    border-radius: 8px;
    padding: 0.5rem 1.5rem;
    font-family: 'DM Sans', sans-serif;
    font-weight: 500;
    transition: background 0.2s;
  }

  .stButton > button:hover {
    background: #2d2d5e;
    color: white;
  }

  .section-header {
    font-family: 'Playfair Display', serif;
    font-size: 1.3rem;
    color: #1a1a2e;
    border-bottom: 2px solid #e5e7eb;
    padding-bottom: 6px;
    margin-bottom: 16px;
  }
</style>
""", unsafe_allow_html=True)


# ─── Session State ───────────────────────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []
if "document_text" not in st.session_state:
    st.session_state.document_text = ""
if "summary" not in st.session_state:
    st.session_state.summary = ""
if "risk_clauses" not in st.session_state:
    st.session_state.risk_clauses = []
if "analyzed" not in st.session_state:
    st.session_state.analyzed = False


# ─── Helpers ─────────────────────────────────────────────────────────────────
def extract_text_from_pdf(uploaded_file):
    text = ""
    with pdfplumber.open(uploaded_file) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n\n"
    return text.strip()


def call_claude(system_prompt: str, user_message: str, api_key: str) -> str:
    client = anthropic.Anthropic(api_key=api_key)
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1500,
        system=system_prompt,
        messages=[{"role": "user", "content": user_message}],
    )
    return response.content[0].text


def call_claude_chat(messages: list, api_key: str, doc_text: str) -> str:
    client = anthropic.Anthropic(api_key=api_key)
    system = f"""You are LexAI, an expert legal document assistant. 
You help users understand legal documents in plain, simple language.
Be concise, clear, and always flag anything that could be risky or unusual.

The user has uploaded the following legal document:
---
{doc_text[:8000]}
---
Answer questions based on this document. If a question is unrelated, politely redirect."""
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1000,
        system=system,
        messages=messages,
    )
    return response.content[0].text


def analyze_document(doc_text: str, api_key: str):
    """Run full analysis: summary + risk clauses."""

    # Summary
    summary_prompt = """You are a legal expert. Summarize this legal document in plain English for a non-lawyer. 
Structure your response as:
1. **What is this document?** (1-2 sentences)
2. **Key Parties** (who is involved)
3. **Main Obligations** (what each party must do)
4. **Key Dates / Deadlines** (if any)
5. **Important Terms** (3-5 bullet points of critical terms)
Keep it under 350 words."""

    summary = call_claude(summary_prompt, doc_text[:8000], api_key)

    # Risk clause detection
    risk_prompt = """Analyze this legal document and identify risky or important clauses.
For each clause found, respond in this exact format (one per line group):
LEVEL: HIGH/MEDIUM/LOW
CLAUSE: <short clause name>
EXPLANATION: <1-2 sentence plain English explanation of the risk or importance>
---
Find up to 8 clauses. Focus on: penalties, liability limitations, auto-renewal, non-compete, indemnification, termination, dispute resolution, intellectual property."""

    risk_raw = call_claude(risk_prompt, doc_text[:8000], api_key)

    # Parse risk clauses
    clauses = []
    blocks = risk_raw.strip().split("---")
    for block in blocks:
        block = block.strip()
        if not block:
            continue
        lines = block.strip().splitlines()
        entry = {}
        for line in lines:
            if line.startswith("LEVEL:"):
                entry["level"] = line.replace("LEVEL:", "").strip()
            elif line.startswith("CLAUSE:"):
                entry["clause"] = line.replace("CLAUSE:", "").strip()
            elif line.startswith("EXPLANATION:"):
                entry["explanation"] = line.replace("EXPLANATION:", "").strip()
        if "clause" in entry and "explanation" in entry:
            clauses.append(entry)

    return summary, clauses


# ─── Sidebar ─────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⚖️ LexAI Settings")
    api_key = st.text_input("Anthropic API Key", type="password", placeholder="sk-ant-...")
    st.markdown("---")
    st.markdown("**How to use:**")
    st.markdown("1. Enter your API key above")
    st.markdown("2. Upload a legal PDF or paste text")
    st.markdown("3. Click **Analyze Document**")
    st.markdown("4. Ask follow-up questions below")
    st.markdown("5. Export your summary anytime")
    st.markdown("---")
    st.markdown("**Supported documents:**")
    st.markdown("- Employment contracts")
    st.markdown("- NDAs")
    st.markdown("- Rental agreements")
    st.markdown("- Service agreements")
    st.markdown("- Terms & Conditions")


# ─── Header ──────────────────────────────────────────────────────────────────
st.markdown('<div class="main-title">⚖️ LexAI</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">Your AI-powered Legal Document Explainer Agent</div>', unsafe_allow_html=True)

# ─── Upload / Input ──────────────────────────────────────────────────────────
col1, col2 = st.columns([1, 1], gap="large")

with col1:
    st.markdown('<div class="section-header">📄 Upload Document</div>', unsafe_allow_html=True)
    uploaded_file = st.file_uploader("Upload a PDF", type=["pdf"], label_visibility="collapsed")
    if uploaded_file:
        with st.spinner("Extracting text from PDF..."):
            st.session_state.document_text = extract_text_from_pdf(uploaded_file)
        st.success(f"✅ PDF loaded — {len(st.session_state.document_text):,} characters extracted")

with col2:
    st.markdown('<div class="section-header">✍️ Or Paste Text</div>', unsafe_allow_html=True)
    pasted = st.text_area(
        "Paste legal text here",
        height=150,
        placeholder="Paste your contract, NDA, or agreement text here...",
        label_visibility="collapsed"
    )
    if pasted.strip():
        st.session_state.document_text = pasted.strip()

# ─── Analyze Button ───────────────────────────────────────────────────────────
st.markdown("---")
if st.button("🔍 Analyze Document", use_container_width=True):
    if not api_key:
        st.error("Please enter your Anthropic API key in the sidebar.")
    elif not st.session_state.document_text:
        st.error("Please upload a PDF or paste document text first.")
    else:
        with st.spinner("LexAI is reading your document..."):
            try:
                summary, risk_clauses = analyze_document(st.session_state.document_text, api_key)
                st.session_state.summary = summary
                st.session_state.risk_clauses = risk_clauses
                st.session_state.analyzed = True
                st.session_state.messages = []  # reset chat on new doc
            except Exception as e:
                st.error(f"Analysis failed: {e}")

# ─── Results ─────────────────────────────────────────────────────────────────
if st.session_state.analyzed:
    st.markdown("---")
    tab1, tab2, tab3 = st.tabs(["📋 Summary", "🚨 Risk Clauses", "💬 Ask Questions"])

    # ── Tab 1: Summary ───────────────────────────────────────────────────────
    with tab1:
        st.markdown('<div class="section-header">Document Summary</div>', unsafe_allow_html=True)
        st.markdown(st.session_state.summary)

        st.markdown("#### Export Summary")
        ecol1, ecol2 = st.columns(2)
        with ecol1:
            pdf_bytes = export_to_pdf(st.session_state.summary, st.session_state.risk_clauses)
            st.download_button(
                label="📥 Download as PDF",
                data=pdf_bytes,
                file_name="lexai_summary.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
        with ecol2:
            word_bytes = export_to_word(st.session_state.summary, st.session_state.risk_clauses)
            st.download_button(
                label="📥 Download as Word",
                data=word_bytes,
                file_name="lexai_summary.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
            )

    # ── Tab 2: Risk Clauses ──────────────────────────────────────────────────
    with tab2:
        st.markdown('<div class="section-header">Risk & Important Clauses</div>', unsafe_allow_html=True)
        if not st.session_state.risk_clauses:
            st.info("No specific risk clauses were detected.")
        else:
            for item in st.session_state.risk_clauses:
                level = item.get("level", "LOW").upper()
                clause = item.get("clause", "Clause")
                explanation = item.get("explanation", "")

                if level == "HIGH":
                    css_class = "risk-high"
                    icon = "🔴"
                elif level == "MEDIUM":
                    css_class = "risk-medium"
                    icon = "🟡"
                else:
                    css_class = "risk-safe"
                    icon = "🟢"

                st.markdown(
                    f'<div class="{css_class}"><strong>{icon} [{level}] {clause}</strong><br>{explanation}</div>',
                    unsafe_allow_html=True,
                )

    # ── Tab 3: Chat ──────────────────────────────────────────────────────────
    with tab3:
        st.markdown('<div class="section-header">Ask LexAI About This Document</div>', unsafe_allow_html=True)

        # Display chat history
        for msg in st.session_state.messages:
            role = msg["role"]
            content = msg["content"]
            if role == "user":
                st.markdown(f'<div class="chat-user">{content}</div>', unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="chat-assistant">{content}</div>', unsafe_allow_html=True)

        # Input
        user_input = st.text_input(
            "Your question",
            placeholder="e.g. What happens if I break this contract? Can I sublet the property?",
            label_visibility="collapsed",
            key="chat_input"
        )

        if st.button("Send ➤", use_container_width=False):
            if not user_input.strip():
                st.warning("Please type a question.")
            elif not api_key:
                st.error("API key required.")
            else:
                st.session_state.messages.append({"role": "user", "content": user_input})
                with st.spinner("LexAI is thinking..."):
                    try:
                        reply = call_claude_chat(
                            st.session_state.messages,
                            api_key,
                            st.session_state.document_text
                        )
                        st.session_state.messages.append({"role": "assistant", "content": reply})
                        st.rerun()
                    except Exception as e:
                        st.error(f"Chat error: {e}")
