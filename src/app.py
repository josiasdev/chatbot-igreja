"""
Interface Web com Streamlit — Chatbot AD Templo Central
Execute: streamlit run src/app.py

Suporta Ollama (local), OpenAI (ChatGPT mini) ou OpenRouter conforme .env.
"""

import sys
from pathlib import Path

import streamlit as st

# Garante que src/ está no path
sys.path.insert(0, str(Path(__file__).parent))

# ─── Caminhos de assets ──────────────────────────────────────────────────────
LOGO_PATH = Path(__file__).parent / "assets" / "logo.jpg"

from chatbot import (
    load_documents,
    split_documents,
    build_vectorstore,
    load_vectorstore,
    build_chain,
    get_embeddings,
    DOCS_DIR,
    PROVIDER_NAME,
    USE_OPENROUTER,
    USE_OPENAI,
    OLLAMA_BASE_URL,
    OLLAMA_LLM_MODEL,
    OLLAMA_EMBED_MODEL,
    OPENAI_MODEL,
    OPENAI_EMBED_MODEL,
    OPENROUTER_MODEL,
    OPENROUTER_EMBED_MODEL,
    OPENROUTER_BASE_URL,
    CATEGORIAS_DOCS,
)

# ─── Configuração da Página ───────────────────────────────────────────────────

st.set_page_config(
    page_title="Assembleia de Deus Templo Central — Assistente",
    page_icon=LOGO_PATH,
    layout="centered",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .stChatMessage { border-radius: 12px; }
    .block-container { max-width: 800px; }
    h1 { color: #1a3a5c; }
    .source-badge {
        background: #e8f0fe;
        border-radius: 6px;
        padding: 2px 8px;
        font-size: 0.75rem;
        color: #1a3a5c;
        margin-right: 4px;
    }
    .ollama-badge {
        background: #d4edda;
        color: #155724;
        border-radius: 6px;
        padding: 3px 10px;
        font-size: 0.78rem;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)


# ─── Sidebar ──────────────────────────────────────────────────────────────────

with st.sidebar:
    if LOGO_PATH.exists():
        st.image(str(LOGO_PATH), width=160)
    else:
        st.title("🕊️")
    st.title("⚙️ Configurações")

    if USE_OPENROUTER:
        st.markdown('<span class="ollama-badge">🟣 OpenRouter — Modelos gratuitos</span>', unsafe_allow_html=True)
        st.caption(f"API: `{OPENROUTER_BASE_URL}`")
    elif USE_OPENAI:
        st.markdown('<span class="ollama-badge">🔵 OpenAI — ChatGPT mini</span>', unsafe_allow_html=True)
        st.caption(f"Modelo: `{OPENAI_MODEL}`")
    else:
        st.markdown('<span class="ollama-badge">🟢 100% Local — Ollama</span>', unsafe_allow_html=True)
        st.caption(f"Servidor: `{OLLAMA_BASE_URL}`")

    st.divider()

    if USE_OPENROUTER:
        llm_model = st.selectbox(
            "🤖 Modelo LLM (OpenRouter)",
            [
                "meta-llama/llama-3.2-3b-instruct:free",
                "microsoft/phi-3.5-mini-128k-instruct:free",
                "google/gemma-2-2b-it:free",
                "mistralai/mistral-7b-instruct:free",
                "cognitivecomputations/dolphin3.0-llama3.1-8b:free",
            ],
            index=0,
            help="Modelos gratuitos do OpenRouter. Veja mais em: openrouter.ai/models",
        )
        embed_model = st.selectbox(
            "🔢 Modelo de Embeddings",
            ["nomic-embed-text", "mxbai-embed-large", "all-minilm"],
            index=0,
            help="Embeddings via Ollama local (gratuito, mesmo com OpenRouter)",
        )
    elif USE_OPENAI:
        llm_model = st.selectbox(
            "🤖 Modelo LLM",
            ["gpt-4o-mini", "gpt-4o", "gpt-4.1-mini"],
            index=0,
            help="Modelo OpenAI para responder perguntas",
        )
        embed_model = st.selectbox(
            "🔢 Modelo de Embeddings",
            ["text-embedding-3-small", "text-embedding-3-large"],
            index=0,
            help="Modelo OpenAI para geração de embeddings",
        )
    else:
        llm_model = st.selectbox(
            "🤖 Modelo LLM",
            ["llama3.2:3b", "llama3.1:8b", "mistral:7b", "gemma2:2b", "phi3:mini"],
            index=0,
            help="Certifique-se de ter baixado o modelo com: ollama pull <modelo>",
        )
        embed_model = st.selectbox(
            "🔢 Modelo de Embeddings",
            ["nomic-embed-text", "mxbai-embed-large", "all-minilm"],
            index=0,
            help="Modelo para geração de embeddings dos documentos",
        )

    st.divider()
    st.subheader("📂 Base de Conhecimento")

    docs_list = list(DOCS_DIR.glob("**/*")) if DOCS_DIR.exists() else []
    doc_files = [f for f in docs_list if f.suffix in (".pdf", ".txt", ".docx")]

    if doc_files:
        st.success(f"{len(doc_files)} arquivo(s) em /docs")
        for f in doc_files:
            st.caption(f"📄 {f.name}")
    else:
        st.warning("Nenhum documento em /docs")

    rebuild = st.button("🔄 Reprocessar documentos", use_container_width=True)

    st.divider()
    st.subheader("🔍 Filtro de Busca")

    # Opções: "Todas" + categorias dinâmicas com nomes amigáveis
    categoria_opcoes = {"Todas": None}
    categoria_opcoes.update(CATEGORIAS_DOCS)

    categoria_selecionada = st.selectbox(
        "Buscar em:",
        options=list(categoria_opcoes.keys()),
        index=0,
        help="Limita a busca a uma categoria de documentos",
    )
    categoria_filtro = categoria_opcoes[categoria_selecionada]

    st.divider()
    if st.button("🗑️ Limpar conversa", use_container_width=True):
        st.session_state.messages = []
        if "chain" in st.session_state and st.session_state.chain is not None:
            st.session_state.chain.clear_memory()
        st.rerun()

    st.caption("Assembleia de Deus Templo Central © 2026")


# ─── Estado da Sessão ─────────────────────────────────────────────────────────

if "messages" not in st.session_state:
    st.session_state.messages = []

if "chain" not in st.session_state:
    st.session_state.chain = None

if "vectorstore_loaded" not in st.session_state:
    st.session_state.vectorstore_loaded = False

if "current_embed_model" not in st.session_state:
    st.session_state.current_embed_model = None


# ─── Inicialização do Chain ───────────────────────────────────────────────────

def initialize_chain(llm_model: str, embed_model: str, rebuild: bool = False, categoria_filtro: str = None):
    embeddings = get_embeddings(embed_model)

    # Se mudou o modelo de embeddings, força rebuild
    force_rebuild = rebuild or (st.session_state.current_embed_model != embed_model)

    vs = None if force_rebuild else load_vectorstore(embeddings)

    if vs is None:
        with st.status("📂 Processando documentos...", expanded=True) as status:
            st.write("Carregando arquivos de /docs...")
            docs = load_documents()
            if not docs:
                status.update(label="❌ Nenhum documento encontrado!", state="error")
                return None
            st.write(f"✓ {len(docs)} arquivo(s) carregado(s)")
            st.write("Dividindo em chunks...")
            chunks = split_documents(docs)
            st.write(f"✓ {len(chunks)} chunks criados")
            st.write(f"Gerando embeddings com `{embed_model}`...")
            vs = build_vectorstore(chunks, embeddings)
            status.update(label="✅ Base de conhecimento pronta!", state="complete")

    st.session_state.current_embed_model = embed_model
    chain = build_chain(vs, llm_model, categoria_filtro=categoria_filtro)
    return chain


# ─── Cabeçalho Principal ──────────────────────────────────────────────────────

col_logo, col_title = st.columns([1, 4], vertical_alignment="center")
with col_logo:
    if LOGO_PATH.exists():
        st.image(str(LOGO_PATH), width=90)
with col_title:
    st.title("Assistente Assembleia de Deus Templo Central")
    st.caption("Pergunte sobre a declaração de fé, doutrina e história da Assembleia de Deus")
    st.markdown(
        f"<small>🤖 <b>{llm_model}</b> &nbsp;|&nbsp; 🔢 <b>{embed_model}</b> &nbsp;|&nbsp; "
        f"🌐 {PROVIDER_NAME}</small>",
        unsafe_allow_html=True,
    )
    if categoria_filtro:
        st.caption(f"🔍 Filtrando por: **{CATEGORIAS_DOCS.get(categoria_filtro, categoria_filtro)}**")
st.divider()


# ─── Verificações ─────────────────────────────────────────────────────────────

if not doc_files:
    st.error(
        f"Nenhum documento encontrado em `{DOCS_DIR}`.\n\n"
        "Adicione seus PDFs/TXTs/DOCXs na pasta `docs/` e clique em **Reprocessar documentos**."
    )
    st.stop()

# Inicializa chain se necessário ou se modelos mudaram
needs_reinit = (
    st.session_state.chain is None
    or rebuild
    or st.session_state.current_embed_model != embed_model
    or st.session_state.get("categoria_filtro") != categoria_filtro
)

if needs_reinit:
    with st.spinner(f"Carregando modelo `{llm_model}`..."):
        st.session_state.chain = initialize_chain(llm_model, embed_model, rebuild=rebuild, categoria_filtro=categoria_filtro)
    st.session_state.vectorstore_loaded = True
    st.session_state.categoria_filtro = categoria_filtro
    if rebuild:
        st.rerun()

if st.session_state.chain is None:
    if USE_OPENROUTER:
        st.error("❌ Não foi possível inicializar. Verifique sua OPENROUTER_API_KEY no .env e se o Ollama está rodando: `ollama serve`")
    elif USE_OPENAI:
        st.error("❌ Não foi possível inicializar. Verifique sua OPENAI_API_KEY no .env")
    else:
        st.error("❌ Não foi possível inicializar. Verifique se o Ollama está rodando: `ollama serve`")
    st.stop()


# ─── Histórico de Mensagens ───────────────────────────────────────────────────

for msg in st.session_state.messages:
    with st.chat_message(msg["role"], avatar="🙋" if msg["role"] == "user" else "🤖"):
        st.markdown(msg["content"])
        if msg.get("sources"):
            cols = st.columns(len(msg["sources"]))
            for i, src in enumerate(msg["sources"]):
                cols[i].caption(f"📖 {src}")


# ─── Mensagem de Boas-vindas ──────────────────────────────────────────────────

if not st.session_state.messages:
    with st.chat_message("assistant", avatar="🤖"):
        st.markdown(
            "Olá! Sou o assistente da **Assembleia de Deus Templo Central**. "
            "Posso ajudá-lo com perguntas sobre nossa **declaração de fé**, "
            "**doutrina** e **história**. Como posso servir você hoje?"
        )


# ─── Input do Usuário ─────────────────────────────────────────────────────────

if question := st.chat_input("Faça sua pergunta sobre a AD..."):
    # Exibe mensagem do usuário
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user", avatar="🙋"):
        st.markdown(question)

    # Gera resposta
    with st.chat_message("assistant", avatar="🤖"):
        with st.spinner("Consultando base de conhecimento..."):
            try:
                result = st.session_state.chain.invoke({"question": question})
                answer = result["answer"]
                source_docs = result.get("source_documents", [])

                st.markdown(answer)

                # Processa fontes
                seen, sources = set(), []
                for doc in source_docs:
                    src = doc.metadata.get("source", "")
                    page = doc.metadata.get("page", "")
                    cat_nome = doc.metadata.get("categoria_nome", doc.metadata.get("categoria", ""))
                    key = f"{src}:{page}"
                    if key not in seen and src:
                        seen.add(key)
                        label = Path(src).name
                        if page != "":
                            label += f" (p.{page+1})"
                        if cat_nome:
                            label += f" [{cat_nome}]"
                        sources.append(label)

                if sources:
                    st.caption("📖 Fontes: " + " | ".join(sources))

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer,
                    "sources": sources,
                })

            except Exception as e:
                if USE_OPENROUTER:
                    error_hint = "💡 Verifique sua OPENROUTER_API_KEY no .env e se o Ollama está rodando: `ollama serve`"
                elif USE_OPENAI:
                    error_hint = "💡 Verifique sua OPENAI_API_KEY no .env"
                else:
                    error_hint = "💡 Verifique se o Ollama está rodando com: `ollama serve`"
                st.error(f"Erro ao processar pergunta: {e}\n\n{error_hint}")
