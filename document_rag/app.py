import streamlit as st
import os
import pickle
from PyPDF2 import PdfReader
from auth_utils import init_db, register_user, verify_user, get_user_role, save_prompt_history, get_prompt_history

# LangChain imports
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.llms import Ollama
from langchain_core.prompts import ChatPromptTemplate
from langchain.chains.combine_documents import create_stuff_documents_chain
from langchain.chains import create_retrieval_chain


# -------------------------------------------------
init_db()
st.set_page_config(page_title="DocuMind", page_icon="🔐")

# Session state
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "username" not in st.session_state:
    st.session_state.username = ""
if "role" not in st.session_state:
    st.session_state.role = "user"

# ---------------- LOGIN / REGISTER ----------------
if not st.session_state.logged_in:
    st.title("🔐 Secure Login System")

    tab1, tab2 = st.tabs(["Login", "Register"])

    with tab1:
        st.subheader("Login")
        username = st.text_input("Username", key="login_user")
        password = st.text_input("Password", type="password", key="login_pass")
        if st.button("Login"):
            if verify_user(username, password):
                st.session_state.logged_in = True
                st.session_state.username = username
                st.session_state.role = get_user_role(username)
                st.success(f"✅ Welcome, {username}! Role: {st.session_state.role}")
                st.rerun()
            else:
                st.error("❌ Invalid username or password")

    with tab2:
        st.subheader("Register")
        new_user = st.text_input("New Username", key="reg_user")
        new_pass = st.text_input("New Password", type="password", key="reg_pass")

        # Only first user becomes admin automatically
        if st.button("Register"):
            role = "admin" if not os.path.exists("users.db") else "user"
            if register_user(new_user, new_pass, role):
                st.success(f"✅ {new_user} registered successfully as '{role}'! Please log in.")
            else:
                st.warning("⚠️ Username already exists.")

    st.stop()

# ---------------- MAIN APP ----------------
st.sidebar.write(f"👤 **User:** {st.session_state.username} ({st.session_state.role})")
if st.sidebar.button("Logout"):
    st.session_state.logged_in = False
    st.session_state.username = ""
    st.session_state.role = "user"
    st.rerun()

st.title("⚡ DocuMind AI")
st.caption("Secure document intelligence — powered by local Llama and FAISS.")

os.makedirs("data", exist_ok=True)

# Folder for each user
user_dir = os.path.join("data", st.session_state.username)
os.makedirs(user_dir, exist_ok=True)

# ---- Upload PDF ----
st.sidebar.subheader("📤 Upload a PDF")
uploaded_file = st.sidebar.file_uploader("Choose a PDF", type="pdf")

if uploaded_file:
    file_path = os.path.join(user_dir, uploaded_file.name)
    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    st.sidebar.success("✅ PDF uploaded successfully!")

# ---- Show Documents in Sidebar ----
st.sidebar.subheader("📁 Uploaded Documents")

if st.session_state.role == "admin":
    all_files = []
    for root, _, files in os.walk("data"):
        for f in files:
            if f.endswith(".pdf"):
                rel_path = os.path.relpath(os.path.join(root, f), "data")
                all_files.append(rel_path)
    pdf_choices = all_files
else:
    pdf_choices = [f for f in os.listdir(user_dir) if f.endswith(".pdf")]

selected_pdf = st.sidebar.selectbox("Select a PDF", pdf_choices)

# ---------------- RAG WORKFLOW ----------------
if selected_pdf:
    pdf_path = os.path.join("data", selected_pdf) if st.session_state.role == "admin" else os.path.join(user_dir, selected_pdf)
    st.info(f"📘 Using document: `{selected_pdf}`")

    # Extract text
    text = ""
    for page in PdfReader(pdf_path).pages:
        text += page.extract_text() or ""

    if not text.strip():
        st.error("❌ No text found in the PDF.")
        st.stop()

    chunks = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50).split_text(text)
    db_path = pdf_path + "_faiss.pkl"

    if os.path.exists(db_path):
        with open(db_path, "rb") as f:
            db = pickle.load(f)
    else:
        st.sidebar.write("🧠 Creating embeddings...")
        embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
        db = FAISS.from_texts(chunks, embeddings)
        with open(db_path, "wb") as f:
            pickle.dump(db, f)
        st.sidebar.success("✅ Embeddings created!")

    retriever = db.as_retriever(search_kwargs={"k": 2})
    llm = Ollama(model="phi:2.7b")

    prompt = ChatPromptTemplate.from_template(
        """You are an assistant that answers questions strictly based on the given PDF context.
        If the answer cannot be found in the context, reply:
        "I couldn’t find that information in the uploaded document."

        Context:
        {context}

        Question:
        {input}

        Answer:"""
    )

    document_chain = create_stuff_documents_chain(llm, prompt)
    rag_chain = create_retrieval_chain(retriever, document_chain)

    st.success("💬 System ready! Ask your question below.")
    query = st.text_input("❓ Your question:")

    if query:
        st.write("**🤔 Thinking...**")
        answer_placeholder = st.empty()
        answer_text = ""

        with st.spinner("Generating answer..."):
            for chunk in rag_chain.stream({"input": query}):
                if "answer" in chunk:
                    answer_text += chunk["answer"]
                    answer_placeholder.markdown(f"**Answer:** {answer_text}")

        st.success("✅ Done!")

        # Save to history
        save_prompt_history(st.session_state.username, selected_pdf, query, answer_text)

    # ---------------- PROMPT HISTORY SECTION ----------------
    st.sidebar.subheader("🕘 Prompt History")

    history = get_prompt_history(st.session_state.username)

    if history:
        for doc, q, a in history[:10]:  # Show latest 10 entries
            with st.sidebar.expander(f"📄 {doc}"):
                st.markdown(f"**Q:** {q}")
                st.markdown(f"**A:** {a}")
    else:
        st.sidebar.info("No prompt history yet.")


