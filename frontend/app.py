import httpx
import streamlit as st

API = "http://127.0.0.1:8000"

def call(method, path, **kwargs):            # one place to talk to the API
    try:
        response = httpx.request(method, API + path, timeout=600, **kwargs)
        response.raise_for_status()
    except httpx.HTTPStatusError as error:
        st.error(f"Request failed: {error.response.text}")
        return None
    except httpx.HTTPError:
        st.error("Cannot reach the API. Is uvicorn running?")
        st.stop()
    return response.json() if response.content else {}


st.set_page_config(page_title="DocuMind AI", page_icon="📄")

with st.sidebar:
    st.title("📄 DocuMind AI")
    files = st.file_uploader("Upload documents", type=["pdf", "docx", "txt", "md"],
                             accept_multiple_files=True)     # drag and drop
    if st.button("Process files") and files:
        for file in files:
            with st.spinner(f"Processing {file.name}..."):
                if call("POST", "/documents/upload",
                        files={"file": (file.name, file.getvalue())}):
                    st.success(f"Added {file.name}")

    documents = {d["id"]: d["filename"] for d in call("GET", "/documents") or []}
    if not documents:
        st.info("Upload a document to begin.")
        st.stop()                               # nothing else to show yet
    selected = st.selectbox("Document", list(documents), format_func=documents.get)
    if st.button("Delete document"):
        call("DELETE", f"/documents/{selected}")
        st.rerun()                              # redraw the page
    if st.button("Clear all history"):
        call("DELETE", "/chat/history")

st.header(documents[selected])
clicked = Nonekey = f"questions-{selected}"
key = f"questions-{selected}"
if key not in st.session_state:              # ask the model only once
    with st.spinner("Preparing suggested questions..."):
        path = f"/documents/{selected}/questions"
        st.session_state[key] = call("GET", path) or []
clicked = None
for text in st.session_state[key]:
    if st.button(text):
        clicked = text
question = st.chat_input("Ask about this document") or clicked

if question:
    with st.spinner("Thinking..."):
        if question.lower().startswith(("summarize", "summarise")):
            call("POST", "/summarize", json={"document_id": selected})
        else:
            call("POST", "/chat",
                 json={"document_id": selected, "question": question})

tools = [("Summarize", "summary"), ("Key points", "key_points"),
         ("Keywords", "keywords")]
for column, (label, style) in zip(st.columns(3), tools):
    if column.button(label):
        with st.spinner("Reading the whole document. This takes a while..."):
            call("POST", "/summarize",
                 json={"document_id": selected, "style": style})

others = [d for d in documents if d != selected]
if others:                                   # needs a second document
    other = st.selectbox("Compare with", others, format_func=documents.get)
    if st.button("Compare"):
        with st.spinner("Comparing..."):
            call("POST", "/compare",
                 json={"document_id": selected, "other_id": other})
            
            
history = [m for m in call("GET", "/chat/history") or []
           if m["document_id"] == selected]
for message in history:
    st.chat_message("user").markdown(message["question"])
    with st.chat_message("assistant"):
        st.markdown(message["answer"])
        with st.popover("Copy"):
            st.code(message["answer"], language=None, wrap_lines=True)
        if message["sources"]:
            with st.expander("Sources"):
                for source in message["sources"]:
                    st.caption(f"{source.get('source')}, {source.get('location')}")
                    st.text(source["text"])

if history:
    report = "\n\n".join(f"Q: {m['question']}\nA: {m['answer']}" for m in history)
    st.download_button("Download chat", report, "documind_chat.txt")