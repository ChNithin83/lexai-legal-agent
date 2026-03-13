# ⚖️ LexAI — Legal Document Explainer Agent

An AI-powered Streamlit app that reads legal documents and explains them in plain English using the **Claude API**.

---

## 🚀 Features

| Feature | Description |
|---|---|
| 📄 PDF Upload | Upload any legal PDF and extract its full text |
| 📋 Plain English Summary | Claude summarizes the document in simple language |
| 🚨 Risk Clause Highlighter | Identifies HIGH / MEDIUM / LOW risk clauses |
| 💬 Multi-turn Q&A Chat | Ask follow-up questions about the document |
| 📥 Export | Download summary as **PDF** or **Word (.docx)** |

---

## 🛠️ Setup & Run

### 1. Clone / Download
```bash
cd legal_agent
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Run the app
```bash
streamlit run app.py
```

### 4. Add your API key
- Open the app in your browser
- Enter your **Anthropic API key** in the sidebar (`sk-ant-...`)
- Get a free key at: https://console.anthropic.com

---

## 📁 Project Structure

```
legal_agent/
├── app.py              # Main Streamlit application
├── export_utils.py     # PDF & Word export functions
├── requirements.txt    # Python dependencies
└── README.md           # This file
```

---

## 🌐 Deploy on Streamlit Cloud

1. Push this folder to a GitHub repo
2. Go to https://streamlit.io/cloud
3. Connect your repo → select `app.py`
4. Add `ANTHROPIC_API_KEY` in Streamlit Secrets (optional — app also accepts it in the UI)

---

## 💡 Supported Document Types

- Employment Contracts
- NDAs (Non-Disclosure Agreements)
- Rental / Lease Agreements
- Service Agreements
- Terms & Conditions
- Any legal text document

---

## ⚠️ Disclaimer

LexAI is for **informational purposes only**. It does not constitute legal advice. Always consult a qualified lawyer for legal matters.

---

Built with ❤️ using Claude API + Streamlit | By Nithin Chowdary
