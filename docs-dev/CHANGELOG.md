# CHANGELOG.md — Histórico de Mudanças

## [1.1.0] - 2026-08-30

### ✨ Adicionado
- **Categorias dinâmicas de documentos** — Descoberta automática de pastas em `docs/topicos/`
  - Nova função `descobrir_categorias()` em `chatbot.py`
  - Mapeamento `pasta_name` → `nome_amigavel` (title case)
  - Injeção de `metadata.categoria` e `metadata.categoria_nome` em cada chunk
- **Filtro de categoria na interface Web** — Sidebar com selectbox "Buscar em:"
  - Opções: "Todas" + categorias descobertas dinamicamente
  - Nomes amigáveis no UI (ex: "Identidade Ad" em vez de "identidade-ad")
  - Badge no header mostrando filtro ativo
  - Fontes na resposta exibem badge `[Categoria]`
- **Reorganização de documentos** — Movidos para subpastas de `docs/topicos/`
  - `identidade-ad/` — Declaração de Fé + História da AD
  - `teologias-sistematicas/` — 22 PDFs teológicos (mantidos)
- **Documentação para desenvolvedores** — Pasta `docs-dev/`
  - `CONTEXT.md` — Visão geral + analogia teológica
  - `ARCHITECTURE.md` — Arquitetura técnica detalhada
  - `DEVELOPMENT.md` — Setup, workflow, debug, deploy
  - `TROUBLESHOOTING.md` — Problemas comuns e soluções

### 🔧 Alterado
- `load_documents()` — Agora carrega por categoria (não mais recursivo único)
  - Usa `DirectoryLoader` por pasta `docs/topicos/<categoria>/`
  - Glob patterns simplificados: `*.pdf`, `*.txt`, `*.docx` (não mais `**/*`)
- `build_chain()` — Novo parâmetro `categoria_filtro: str = None`
  - Aplica `filter={"categoria": categoria_filtro}` no retriever MMR
- `ChatChain` — Construtor aceita `categoria_filtro` para reuso
- `initialize_chain()` (app.py) — Aceita e passa `categoria_filtro`
- Session state — Adicionado `categoria_filtro` para detectar mudança de filtro
- Header — Mostra "Filtrando por: **Nome Amigável**" quando filtro ativo

### 🐛 Corrigido
- Metadados de categoria agora propagados corretamente aos chunks filhos (via `RecursiveCharacterTextSplitter`)
- Filtro no retriever usa `search_kwargs` nativo do FAISS (eficiente, no índice)

### 📝 Notas de Migração
- **Documentos na raiz de `docs/`** devem ser movidos para `docs/topicos/<categoria>/`
- **Vectorstore antigo** (`data/vectorstore/`) é incompatível — rode `--rebuild` ou clique "Reprocessar documentos"
- **CLI** não tem filtro de categoria (mantido simples) — usa `categoria_filtro=None`

---

## [1.0.0] - 2026-08-XX (Versão Inicial)

### ✨ Funcionalidades Base
- Chatbot RAG com LangChain LCEL + FAISS
- Três provedores: Ollama (local), OpenAI, OpenRouter (gratuito)
- Interface Web (Streamlit) + CLI interativo
- Carregamento PDF/TXT/DOCX recursivo em `docs/`
- Embeddings: Ollama (`nomic-embed-text`) ou OpenAI (`text-embedding-3-small`)
- Busca vetorial MMR (k=5, fetch_k=10)
- Histórico de conversa (5 trocas / 10 mensagens)
- Citação de fontes com página
- Configuração via `.env` (detecção automática de provedor)
- ASCII logo no CLI

### 📁 Estrutura Inicial
```
docs/
├── declaracao_de_fe.pdf
├── historia_ad.pdf
└── topicos/
    └── teologias-sistematicas/  # 22 PDFs
```

---

## 📋 Roadmap (Próximas Versões)

### [1.2.0] - Qualidade de Resposta
- [ ] Reranker (cross-encoder) para melhor precisão
- [ ] Few-shot examples no SYSTEM_TEMPLATE
- [ ] Streaming de resposta (token-by-token no Streamlit)

### [1.3.0] - Observabilidade
- [ ] Logs estruturados (JSON)
- [ ] Métricas: latência, tokens, recall@k
- [ ] Integração LangSmith (opcional)

### [1.4.0] - Multi-tenancy
- [ ] Vectorstores isolados por igreja/cliente
- [ ] API REST (FastAPI) além do Streamlit
- [ ] Autenticação/autorização

### [2.0.0] - Escala
- [ ] Cache de embeddings (SQLite/Redis)
- [ ] Processamento assíncrono de ingestão
- [ ] Kubernetes deployment manifests

---

## 🏷️ Versionamento

**SemVer**: MAJOR.MINOR.PATCH
- MAJOR: Breaking changes (API, estrutura de dados)
- MINOR: Novas features backward-compatible
- PATCH: Bugfixes, docs, refatorações internas

---

*Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.0.0/)*