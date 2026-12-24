import os

import httpx
import streamlit as st

API = os.getenv("API_URL", "http://127.0.0.1:8000")
TOOLS = {"summary": "📝 Summary", "key_points": "🎯 Key points",
         "keywords": "🏷️ Keywords"}
CSS = """<style>
.block-container {max-width: 60rem; padding-top: 3rem;}
.hero {padding: 1.4rem 1.8rem; border-radius: 1rem; color: white;
       background: linear-gradient(120deg, #4f46e5, #7c3aed); margin-bottom: 1rem;}
.hero h1 {color: white; font-size: 1.8rem; margin: 0; padding: 0;}
.hero p {margin: .3rem 0 0; opacity: .85;}
[data-testid="stSidebar"] {border-right: 1px solid rgba(128,128,128,.2);}
[data-testid="stBottomBlockContainer"] {max-width: 60rem;}
</style>"""


def call(method, path, **kwargs):
    try:
        response = httpx.request(method, API + path, timeout=900, **kwargs)
        response.raise_for_status()
    except httpx.HTTPStatusError as error:
        try:
            detail = error.response.json()["detail"]
        except (ValueError, KeyError):
            detail = "The server had a problem. Check the uvicorn window."
        st.error(detail)
        return None
    except httpx.HTTPError:
        st.error("Cannot reach the API. Start uvicorn, then refresh.")
        st.stop()
    return response.json() if response.content else {}


def is_insight(message):          # summaries and comparisons, not chat
    title = message["question"]
    return title in TOOLS or title.startswith("Compare with ")


st.set_page_config(page_title="DocuMind AI", page_icon="🧠")
st.markdown(CSS, unsafe_allow_html=True)    # fixed text only, never user data
st.markdown('<div class="hero"><h1>🧠 DocuMind AI</h1><p>Ask your documents '
            'anything. Private, local and cited.</p></div>', unsafe_allow_html=True)

with st.sidebar:
    status = call("GET", "/health")
    st.subheader("Workspace")
    st.caption(f"🟢 Online · {status.get('model', 'local model')}")
    new_chat = st.button("✨ New chat", width="stretch")
    files = st.file_uploader("Add documents", type=["pdf", "docx", "txt", "md"],
                             accept_multiple_files=True)
    if st.button("Process files", type="primary", width="stretch",
                 disabled=not files):
        for file in files:
            with st.spinner(f"Indexing {file.name}..."):
                if call("POST", "/documents/upload",
                        files={"file": (file.name, file.getvalue())}):
                    st.toast(f"Added {file.name}", icon="✅")
    documents = {d["id"]: d for d in call("GET", "/documents") or []}
    selected = st.multiselect("Chat with", list(documents),
                              default=list(documents)[:1], max_selections=5,
                              format_func=lambda i: documents[i]["filename"])
    if documents:
        with st.expander("Manage documents"):
            for doc_id, doc in documents.items():
                name, button = st.columns([4, 1])
                name.caption(f"{doc['filename']} · {doc['chunk_count']} chunks")
                if button.button("🗑️", key=f"del-{doc_id}", help="Delete"):
                    call("DELETE", f"/documents/{doc_id}")
                    st.rerun()

if not selected:
    for column, (title, text) in zip(st.columns(3), [
            ("📤 Upload", "Add PDF, Word, text or Markdown files."),
            ("💬 Ask", "Get answers with the source passages."),
            ("🧰 Analyse", "Summarise, extract and compare.")]):
        with column.container(border=True):
            st.markdown(f"**{title}**")
            st.caption(text)
    st.info("Upload or select a document in the sidebar to begin.")
    st.stop()

conversation = ",".join(sorted(selected))     # one history per selection
if new_chat:
    call("DELETE", "/chat/history", params={"conversation": conversation})
history = [m for m in call("GET", "/chat/history") or []
           if m["document_id"] == conversation]
chat = history
chat_tab, insight_tab = st.tabs(["💬 Chat", "🧰 Insights"])
clicked = None

with chat_tab:
    st.caption("Using: " + ", ".join(documents[i]["filename"] for i in selected))
    for message in chat:
        st.chat_message("user").markdown(message["question"])
        with st.chat_message("assistant"):
            st.markdown(message["answer"])
            with st.popover("📋 Copy"):
                st.code(message["answer"], language=None, wrap_lines=True)
            if message["sources"]:
                with st.expander(f"📚 {len(message['sources'])} source passages"):
                    for source in message["sources"]:
                        with st.container(border=True):
                            st.caption(f"📄 {source.get('source')} · "
                                       f"{source.get('location')}")
                            st.text(source["text"])
    if not chat:
        key = f"questions-{selected[0]}"
        if key not in st.session_state:
            with st.spinner("Preparing suggested questions..."):
                path = f"/documents/{selected[0]}/questions"
                st.session_state[key] = call("GET", path) or []
        st.markdown("##### Try asking")
        for text in st.session_state[key]:
            if st.button(text, width="stretch"):
                clicked = text
    else:
        report = "\n\n".join(f"Q: {m['question']}\nA: {m['answer']}" for m in chat)
        st.download_button("⬇️ Download chat", report, "documind_chat.txt")

with insight_tab:
    if len(selected) == 1:
        for column, (style, label) in zip(st.columns(3), TOOLS.items()):
            if column.button(label, width="stretch"):
                with st.spinner("Reading the document..."):
                    if call("POST", "/summarize", json={
                            "document_id": selected[0], "style": style}):
                        st.rerun()
    elif len(selected) == 2:
        if st.button("⚖️ Compare these two", type="primary"):
            with st.spinner("Comparing..."):
                if call("POST", "/compare", json={
                        "document_id": selected[0], "other_id": selected[1]}):
                    st.rerun()
    else:
        st.info("Select one document to summarise, or two to compare.")
    # a comparison is saved under the first document, so look up each one
    saved = [m for m in call("GET", "/chat/history") or []
             if is_insight(m) and m["document_id"] in selected]
    for number, message in enumerate(reversed(saved)):
        with st.container(border=True):
            title = TOOLS.get(message["question"], message["question"])
            st.markdown(f"**{title}** · {documents[message['document_id']]['filename']}")
            st.markdown(message["answer"])
            st.download_button("⬇️ Download", message["answer"],
                               "documind_insight.txt", key=f"dl-{number}")

question = st.chat_input("Ask about your selected documents") or clicked
if question:
    with chat_tab:
        st.chat_message("user").markdown(question)
        with st.spinner("Searching and thinking..."):
            wants_summary = question.lower().startswith(("summarize", "summarise"))
            if wants_summary and len(selected) == 1:     # whole document
                done = call("POST", "/summarize", json={"document_id": selected[0]})
            else:
                done = call("POST", "/chat", json={"document_ids": selected,
                                                   "question": question})
            if done:
                st.rerun()
