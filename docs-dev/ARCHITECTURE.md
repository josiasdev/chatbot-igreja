# ARCHITECTURE.md — Arquitetura Técnica Detalhada

## Visão Geral

Sistema RAG (Retrieval-Augmented Generation) construído com **LangChain v1.x (LCEL)** + **FAISS** + **Streamlit**.

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐     ┌──────────┐
│  DOCUMENTOS │────▶│  LOAD/SPLIT  │────▶│  EMBEDDINGS │────▶│  FAISS   │
│  (PDF/TXT)  │     │  (chunks)    │     │  (vetores)  │     │ (index)  │
└─────────────┘     └──────────────┘     └─────────────┘     └──────────┘
                                                                        │
                                                                        ▼
┌─────────────┐     ┌──────────────┐     ┌─────────────┐     ┌──────────┐
│  RESPOSTA   │◀────│    CHAIN     │◀────│  RETRIEVER  │◀────│  QUERY   │
│  + FONTES   │     │  (LLM+RAG)   │     │  (MMR k=5)  │     │  EMBED   │
└─────────────┘     └──────────────┘     └─────────────┘     └──────────┘
```

---

## Módulos Principais

### `src/chatbot.py` — Core (CLI + Lógica Compartilhada)

| Função/Classe | Responsabilidade |
|---------------|------------------|
| `descobrir_categorias()` | Descobre pastas em `docs/topicos/` → `{id: nome_amigavel}` |
| `load_documents()` | Carrega PDFs/TXTs/DOCX por categoria, injeta `metadata.categoria` |
| `split_documents()` | `RecursiveCharacterTextSplitter(chunk_size=1000, overlap=200)` |
| `get_embeddings()` | Factory: OpenAIEmbeddings OU OllamaEmbeddings (conforme `.env`) |
| `build_vectorstore()` | `FAISS.from_documents()` + `save_local()` |
| `load_vectorstore()` | `FAISS.load_local()` com `allow_dangerous_deserialization=True` |
| `build_chain()` | Monta LCEL chain: retriever → prompt → LLM → StrOutputParser |
| `ChatChain` | Wrapper stateful: histórico, retriever, `invoke()` retorna `{answer, source_documents}` |
| `run_cli()` | Loop interativo terminal com ASCII logo |

**Entry Points:**
- `main(rebuild, llm_model, embed_model)` — CLI
- `build_chain(vectorstore, llm_model, categoria_filtro)` — Usado por `app.py`

---

### `src/app.py` — Interface Web (Streamlit)

| Seção | Responsabilidade |
|-------|------------------|
| **Sidebar** | Configurações: provedor, modelos, embeddings, **filtro de categoria**, reprocessar, limpar |
| **Session State** | `messages[]`, `chain`, `vectorstore_loaded`, `current_embed_model`, `categoria_filtro` |
| `initialize_chain()` | Carrega/cria vectorstore, monta `ChatChain` com `categoria_filtro` |
| **Chat Loop** | `st.chat_input` → `chain.invoke()` → exibe resposta + fontes com badge `[Categoria]` |
| **Header** | Logo + título + badges (modelo, embedding, provedor, filtro ativo) |

---

## Fluxo de Inicialização (Web)

```
streamlit run src/app.py
       │
       ▼
┌──────────────────────────────────────┐
│ Session State Init                   │
│ messages=[], chain=None, ...         │
└──────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────┐
│ Sidebar Render                       │
│ - Select LLM model                   │
│ - Select Embedding model             │
│ - Select Categoria (Todas/Identidade │
│   Ad/Teologias Sistemáticas/...)     │
│ - Button "Reprocessar documentos"    │
└──────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────┐
│ needs_reinit?                        │
│ (chain None OR rebuild OR embed      │
│  changed OR categoria changed)       │
└──────────────────────────────────────┘
       │
       ├── YES ▶ initialize_chain() ──▶ build_chain(categoria_filtro)
       │         │
       │         ▼
       │   ┌──────────────────────────┐
       │   │ vectorstore exists?      │
       │   │   NO ▶ load_documents()  │
       │   │        split_documents() │
       │   │        build_vectorstore()│
       │   │   YES ▶ load_vectorstore()│
       │   └──────────────────────────┘
       │
       ▼
┌──────────────────────────────────────┐
│ Chat Interface                       │
│ st.chat_message + st.chat_input      │
└──────────────────────────────────────┘
```

---

## LCEL Chain Details

```python
# build_chain() monta:
rag_chain = (
    RunnablePassthrough.assign(
        context=lambda x: format_docs(retriever.invoke(x["question"]))
    )
    | prompt                          # ChatPromptTemplate(system, history, human)
    | llm                             # ChatOllama / ChatOpenAI
    | StrOutputParser()               # Extrai string da AIMessage
)

# ChatChain.invoke():
source_docs = retriever.invoke(question)  # Para citar fontes
answer = rag_chain.invoke({
    "question": question,
    "chat_history": self.chat_history     # Últimas 10 msgs
})
# Atualiza histórico
return {"answer": answer, "source_documents": source_docs}
```

---

## Configuração por Ambiente (`.env`)

```python
# Detecção automática (prioridade):
USE_OPENROUTER = bool(OPENROUTER_API_KEY)
USE_OPENAI     = bool(OPENAI_API_KEY) and not USE_OPENROUTER
# Else: Ollama

# Embeddings:
if USE_OPENAI:
    OpenAIEmbeddings(model=OPENAI_EMBED_MODEL)
else:
    OllamaEmbeddings(model=OLLAMA_EMBED_MODEL or OPENROUTER_EMBED_MODEL,
                     base_url=OLLAMA_BASE_URL)
```

---

## Metadados dos Documentos

Cada chunk no FAISS carrega:

```python
doc.metadata = {
    "source": "docs/topicos/identidade-ad/declaracao_de_fe.pdf",
    "page": 0,                    # 0-indexed
    "categoria": "identidade-ad", # ID da pasta
    "categoria_nome": "Identidade Ad",  # Nome amigável
    # ... outros metadados do PyPDFLoader
}
```

---

## Busca Vetorial (MMR)

```python
retriever = vectorstore.as_retriever(
    search_type="mmr",                    # Maximal Marginal Relevance
    search_kwargs={
        "k": TOP_K,                       # 5 resultados finais
        "fetch_k": 10,                    # Busca 10, diversifica para 5
        "filter": {"categoria": "..."}    # Opcional
    }
)
```

**Por que MMR?** Evita chunks redundantes do mesmo documento, traz diversidade semântica.

---

## Histórico de Conversa

```python
# ChatChain mantém:
self.chat_history = []  # List[HumanMessage, AIMessage, ...]

# No invoke():
self.chat_history.append(HumanMessage(content=question))
self.chat_history.append(AIMessage(content=answer))
if len(self.chat_history) > 10:
    self.chat_history = self.chat_history[-10:]  # Janela deslizante
```

**Limite:** 5 trocas (10 mensagens) — equilibra contexto vs. token limit.

---

## Extensibilidade

### Adicionar Nova Categoria
1. Crie pasta em `docs/topicos/nova-categoria/`
2. Coloque PDFs/TXTs/DOCXs
3. Reinicie Streamlit (auto-detecta)
4. Selecione no filtro "Buscar em:"

### Trocar Splitter
```python
# Em split_documents():
splitter = RecursiveCharacterTextSplitter(
    chunk_size=1500,   # Mais contexto por chunk
    chunk_overlap=300,
    separators=["\n\n", "\n", ".", "!", "?", ",", " "],
)
```

### Adicionar Reranker
```python
# Em build_chain(), após retriever:
from langchain.retrievers import ContextualCompressionRetriever
from langchain_community.cross_encoders import HuggingFaceCrossEncoder

reranker = HuggingFaceCrossEncoder(model_name="cross-encoder/ms-marco-MiniLM-L-6-v2")
compression_retriever = ContextualCompressionRetriever(
    base_compressor=reranker, base_retriever=retriever
)
```

---

## Dependências Críticas (`requirements.txt`)

```
langchain>=1.3.0          # Core LCEL
langchain-community>=0.4.0 # Loaders, FAISS, Ollama
langchain-ollama>=1.1.0   # Ollama integration
langchain-openai>=0.3.0   # OpenAI/OpenRouter integration
faiss-cpu==1.10.0         # Vectorstore local
pypdf==5.4.0              # PDF loader
python-docx==1.1.2        # DOCX loader
docx2txt==0.8             # DOCX fallback
streamlit==1.45.0         # Web UI
python-dotenv==1.0.1      # .env loading
```

---

## Performance Notes

| Operação | Tempo Típico | Otimização |
|----------|--------------|------------|
| Load 24 PDFs | ~3-5s | `use_multithreading=True` |
| Split 24 docs → ~500 chunks | ~1s | Já otimizado |
| Embeddings (Ollama local) | ~10-30s | GPU se disponível (`OLLAMA_NUM_GPU`) |
| FAISS build + save | ~2s | Nativo C++ |
| Query (retrieve + LLM) | ~1-3s | MMR + cache de embeddings |

---

## Segurança

- **API Keys**: Só no `.env` (não versionado), headers `HTTP-Referer` + `X-Title` no OpenRouter
- **Deserialização FAISS**: `allow_dangerous_deserialization=True` — necessário para `FAISS.load_local()`, só use índices confiáveis (gerados localmente)
- **Nenhum dado sensível** enviado aos logs — apenas contagens e status

---

*Arquivo gerado em 2026-08-30 para onboarding de novos desenvolvedores*