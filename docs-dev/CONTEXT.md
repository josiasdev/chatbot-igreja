# CONTEXT.md — Visão Geral do Projeto para Novos Devs

## 🎯 Propósito
Chatbot RAG (Retrieval-Augmented Generation) para a **Assembleia de Deus Templo Central**.
Responde perguntas sobre: **Declaração de Fé**, **História da AD**, **Doutrina**, **Teologia Sistemática Pentecostal**.

---

## 🏗️ Arquitetura (LCEL — LangChain Expression Language)

```
┌─────────────────────────────────────────────────────────────────┐
│                        USUÁRIO                                  │
│                  (Web: Streamlit | CLI)                         │
└──────────────────────────┬──────────────────────────────────────┘
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                     CHAT CHAIN (ChatChain)                      │
│  • Histórico de conversa (últimas 5 trocas = 10 mensagens)     │
│  • Invoca retriever + LLM chain                                 │
└──────────────────────────┬──────────────────────────────────────┘
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                    RETRIEVER (MMR Search)                       │
│  • FAISS Vectorstore (local, gratuito, ultra-rápido)           │
│  • Busca: k=5, fetch_k=10, MMR (diversidade)                   │
│  • Filtro opcional: metadata.categoria (identidade-ad, etc.)   │
└──────────────────────────┬──────────────────────────────────────┘
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                      VECTORSTORE (FAISS)                        │
│  • Chunks ~1000 chars, overlap 200                             │
│  • Embeddings: Ollama (nomic-embed-text) ou OpenAI             │
│  • Metadados: source, page, categoria, categoria_nome          │
└──────────────────────────┬──────────────────────────────────────┘
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                      DOCUMENTOS (docs/)                         │
│  docs/topicos/                                                  │
│  ├── identidade-ad/           → Declaração de Fé + História    │
│  ├── teologias-sistematicas/  → 22 PDFs teológicos             │
│  └── (novas pastas auto-detectadas)                            │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🔄 Fluxo de Dados (RAG)

1. **Ingestão** (`load_documents` → `split_documents` → `build_vectorstore`)
   - `DirectoryLoader` recursivo em `docs/topicos/<categoria>/`
   - Injeta `metadata.categoria` (ex: "identidade-ad") e `metadata.categoria_nome` (ex: "Identidade Ad")
   - `RecursiveCharacterTextSplitter`: chunk_size=1000, chunk_overlap=200
   - `FAISS.from_documents()` + `save_local()`

2. **Consulta** (`ChatChain.invoke`)
   - Pergunta → `retriever.invoke(question)` (com filtro se houver)
   - Top 5 chunks → `format_docs()` → contexto do prompt
   - LLM (Ollama/OpenAI/OpenRouter) + histórico → resposta
   - Retorna `{answer, source_documents[]}`

3. **Resposta** (Streamlit)
   - Exibe resposta + fontes com badge da categoria `[Identidade Ad]`

---

## ⚙️ Três Provedores (Detecção Automática via `.env`)

| Prioridade | Variável `.env` | LLM | Embeddings | Custo |
|------------|-----------------|-----|------------|-------|
| 1ª | `OPENROUTER_API_KEY` | Modelos gratuitos (Llama, Phi, Gemma, Mistral, Dolphin) | Ollama local (`nomic-embed-text`) | **Zero** |
| 2ª | `OPENAI_API_KEY` | `gpt-4o-mini` (default) | OpenAI (`text-embedding-3-small`) | ~$0.001/pergunta |
| 3ª | (nenhuma) | Ollama local (`llama3.2:3b`) | Ollama local (`nomic-embed-text`) | **Zero** |

> **OpenRouter usa Ollama local para embeddings** → 100% gratuito mesmo com LLM na nuvem.

---

## 📁 Estrutura de Pastas

```
ia-igreja/
├── docs/
│   └── topicos/
│       ├── identidade-ad/          # Declaração de Fé, História
│       ├── teologias-sistematicas/ # 22 PDFs teológicos
│       └── (auto-detecta novas pastas)
├── data/
│   └── vectorstore/                # Índice FAISS (index.faiss + index.pkl)
├── src/
│   ├── chatbot.py                  # Core RAG (CLI + lógica compartilhada)
│   ├── app.py                      # Interface Web (Streamlit)
│   └── assets/logo.jpg
├── docs-dev/                       # ← ESTA PASTA (documentação para devs)
├── venv/                           # Ambiente virtual (não versionar)
├── .env                            # Config local (não versionar)
├── .env.example                    # Template
├── requirements.txt
└── README.md
```

---

## 🔑 Variáveis de Ambiente (.env)

```bash
# Provedor (prioridade: OpenRouter > OpenAI > Ollama)
OPENROUTER_API_KEY=sk-or-xxx        # Gratuito em openrouter.ai
OPENROUTER_MODEL=meta-llama/llama-3.2-3b-instruct:free
OPENROUTER_EMBED_MODEL=nomic-embed-text  # Via Ollama local

OPENAI_API_KEY=sk-xxx
OPENAI_MODEL=gpt-4o-mini
OPENAI_EMBED_MODEL=text-embedding-3-small

OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_LLM_MODEL=llama3.2:3b
OLLAMA_EMBED_MODEL=nomic-embed-text

# Gerais
TEMPERATURE=0.2
TOP_K=5
```

---

## 🚀 Como Rodar

### Web (Recomendado)
```bash
source venv/bin/activate
streamlit run src/app.py
# Acesse http://localhost:8501
```

### CLI
```bash
source venv/bin/activate
python src/chatbot.py              # Chat interativo
python src/chatbot.py --rebuild    # Força reindexação
python src/chatbot.py --llm llama3.1:8b --embed nomic-embed-text
```

---

## 🧠 Conceitos-Chave para Manutenção

### Categorias Dinâmicas
- **Descoberta**: `descobrir_categorias()` lê pastas em `docs/topicos/`
- **Mapeamento**: `pasta_name` → `nome_amigavel` (title case, espaços)
- **Metadados injetados**: `categoria` (id), `categoria_nome` (label)
- **Filtro no retriever**: `search_kwargs={"filter": {"categoria": "identidade-ad"}}`

### Vectorstore FAISS
- **Persistência**: `data/vectorstore/index.faiss` + `index.pkl`
- **Reindexação**: Delete a pasta `data/vectorstore/` ou use `--rebuild`
- **Troca de modelo de embedding**: Força rebuild automático (via `current_embed_model` no session_state)

### ChatChain (Wrapper)
- Mantém `chat_history` em memória (últimas 10 mensagens)
- Expõe `source_documents` para citar fontes
- `clear_memory()` zera histórico

---

## 🐛 Debug Comum

| Problema | Causa Provável | Solução |
|----------|----------------|---------|
| "Nenhum documento encontrado" | `docs/topicos/` vazio ou sem PDFs | Adicione PDFs nas subpastas |
| Erro de embedding Ollama | `ollama serve` não rodando | `ollama serve` em outro terminal |
| Erro OpenRouter | API key inválida ou sem crédito | Verifique `.env` e openrouter.ai/keys |
| Resposta sem fontes | Retriever não encontrou chunks relevantes | Aumente `TOP_K` ou verifique documentos |
| Categoria não aparece no filtro | Pasta criada após iniciar app | Reinicie o Streamlit (recarrega `CATEGORIAS_DOCS`) |

---

## 📚 Próximos Passos (Roadmap)

1. **Reranker** (ex: `cross-encoder/ms-marco-MiniLM-L-6-v2`) para melhor precisão
2. **Cache de embeddings** para acelerar rebuilds
3. **Streaming de resposta** (LLM token-by-token no Streamlit)
4. **Avaliação automática** (RAGAS, LangSmith)
5. **Multi-tenancy** (várias igrejas, vectorstores isolados)

---

## 🕊️ Analogia Teológica (Para Lembrar)

| Técnico | Espiritual |
|---------|------------|
| Vectorstore | **Arca da Aliança** — guarda a Palavra (embeddings) |
| Retriever | **Sumo Sacerdote** — entra no Santo dos Santos, busca, traz |
| Embeddings | **Escrita nos corações** (Jr 31:33) — sentido além da letra |
| Chunks | **Porções** — "preceito sobre preceito" (Is 28:10) |
| Categoria | **Câmaras do Templo** — cada tesouro no seu lugar |
| Temperature 0.2 | **Sóbrio, vigilante** (1 Pe 5:8) — não "alucina" |
| Histórico (5 trocas) | **Memória da aliança** — contexto da conversa |

---

*Última atualização: 2026-08-30*
*Projeto: Chatbot AD Templo Central*
*Equipe: Francisco Josias da Silva Batista, Samuel Santos*