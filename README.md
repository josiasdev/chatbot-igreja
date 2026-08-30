# 🕊️ Chatbot AD Templo Central

Assistente inteligente com **RAG (Retrieval-Augmented Generation)** para responder perguntas
sobre a doutrina, declaração de fé e história da Assembleia de Deus.

**Suporta dois provedores:**
- 🟢 **Ollama** (100% local, gratuito, sem API key)
- 🔵 **OpenAI** (ChatGPT mini via API — basta configurar a chave no `.env`)

---

## 🗂️ Estrutura do Projeto

```
ad_chatbot/
├── docs/                    ← Coloque seus documentos aqui (PDF, TXT, DOCX)
│   ├── declaracao_de_fe.pdf
│   ├── historia_ad.pdf
│   └── ...
├── data/
│   └── vectorstore/         ← Índice FAISS gerado automaticamente
├── src/
│   ├── chatbot.py           ← Lógica principal (CLI)
│   └── app.py               ← Interface Web (Streamlit)
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

---

## ⚙️ Instalação

### 1. Pré-requisitos
- Python 3.10+
- **Opção A (Ollama)**: [Ollama](https://ollama.com) instalado com modelos baixados
- **Opção B (OpenAI)**: Conta na [OpenAI](https://platform.openai.com) com créditos

### 2. Clone e configure o ambiente

```bash
# Crie e ative o ambiente virtual
python -m venv venv
source venv/bin/activate        # Linux/Mac
venv\Scripts\activate           # Windows

# Instale as dependências
pip install -r requirements.txt
```

### 3. Configure o provedor

```bash
cp .env.example .env
# Edite o .env escolhendo o provedor:
#   Opção A — Ollama: descomente as variáveis OLLAMA_*
#   Opção B — OpenAI: descomente OPENAI_API_KEY e configure sua chave
```

### 4. Adicione os documentos

Coloque os arquivos na pasta `docs/`:
- `declaracao_de_fe.pdf` — Declaração de Fé das Assembleias de Deus no Brasil
- `historia_ad.pdf` — Livro de história da AD
- Qualquer outro PDF, TXT ou DOCX relevante

---

## 🚀 Execução

### Interface Web (recomendado)

```bash
streamlit run src/app.py
```

Acesse `http://localhost:8501` no navegador.

### Terminal (CLI)

```bash
python src/chatbot.py

# Forçar reprocessamento dos documentos:
python src/chatbot.py --rebuild
```

---

## 💡 Como funciona (RAG)

```
Sua pergunta
     │
     ▼
[Embedding da pergunta]    ←── Ollama (nomic-embed-text) ou OpenAI (text-embedding-3-small)
     │
     ▼
[Busca vetorial no FAISS]  ←── docs/ (PDF, TXT, DOCX)
     │                              indexados na 1ª execução
     ▼
[Top 5 trechos relevantes]
     │
     ▼
[LLM + contexto]           ←── Ollama (llama3.2) ou OpenAI (gpt-4o-mini)
     │
     ▼
Resposta embasada nos documentos
```

1. **Ingestão**: PDFs/TXTs são carregados, divididos em chunks de ~1000 caracteres
2. **Embeddings**: Cada chunk vira um vetor numérico (Ollama `nomic-embed-text` ou OpenAI `text-embedding-3-small`)
3. **Indexação**: Vetores salvos no FAISS (busca ultra-rápida local, sem custo)
4. **Consulta**: Sua pergunta é comparada com os chunks — os mais similares são enviados ao LLM
5. **Resposta**: O modelo responde baseando-se apenas nos documentos + histórico da conversa

---

## 🔧 Personalização

### Trocar o modelo LLM
Basta editar o `.env`:
```env
# Para OpenAI
OPENAI_MODEL=gpt-4o          # mais preciso que o mini

# Para Ollama
OLLAMA_LLM_MODEL=llama3.1:8b # mais preciso que o 3.2:3b
```

### Ajustar o tamanho dos chunks
```python
splitter = RecursiveCharacterTextSplitter(
    chunk_size=1500,   # maior = mais contexto por chunk
    chunk_overlap=300,
)
```

---

## 💰 Estimativa de Custo (OpenAI)

| Etapa | Modelo | Custo estimado |
|---|---|---|
| Indexar 200 pgs de PDF | text-embedding-3-small | ~$0.02 |
| Por pergunta respondida | gpt-4o-mini | ~$0.001 |

> 💡 **Usando Ollama?** Custo zero! Todas as operações são 100% locais e gratuitas.

## 🙏 Sugestões de documentos para indexar

- Declaração de Fé das Assembleias de Deus no Brasil
- História das Assembleias de Deus no Brasil (Bernardo Johnson / Lewi Pethrus)
- Estatuto da AD Templo Central
- Sermões e estudos bíblicos em texto
- Apostilas de escola bíblica dominical
