# 🕊️ Chatbot AD Templo Central

Assistente inteligente com **RAG (Retrieval-Augmented Generation)** para responder perguntas
sobre a doutrina, declaração de fé e história da Assembleia de Deus.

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
├── requirements.txt
└── README.md
```

---

## ⚙️ Instalação

### 1. Pré-requisitos
- Python 3.10+
- Conta na [OpenAI](https://platform.openai.com) com créditos

### 2. Clone e configure o ambiente

```bash
# Crie e ative o ambiente virtual
python -m venv venv
source venv/bin/activate        # Linux/Mac
venv\Scripts\activate           # Windows

# Instale as dependências
pip install -r requirements.txt
```

### 3. Configure a API Key

```bash
cp .env.example .env
# Edite o .env e coloque sua OPENAI_API_KEY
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
[Embedding da pergunta]
     │
     ▼
[Busca vetorial no FAISS]  ←── docs/ (PDF, TXT, DOCX)
     │                              indexados na 1ª execução
     ▼
[Top 5 trechos relevantes]
     │
     ▼
[GPT-4o-mini + contexto]
     │
     ▼
Resposta embasada nos documentos
```

1. **Ingestão**: PDFs/TXTs são carregados, divididos em chunks de ~1000 caracteres
2. **Embeddings**: Cada chunk vira um vetor numérico (text-embedding-3-small)
3. **Indexação**: Vetores salvos no FAISS (busca ultra-rápida local, sem custo)
4. **Consulta**: Sua pergunta é comparada com os chunks — os mais similares são enviados ao GPT
5. **Resposta**: O modelo responde baseando-se apenas nos documentos + histórico da conversa

---

## 🔧 Personalização

### Trocar o modelo LLM
Em `src/chatbot.py`, linha do `ChatOpenAI`:
```python
llm = ChatOpenAI(model="gpt-4o", temperature=0.2)  # mais preciso
```

### Ajustar o tamanho dos chunks
```python
splitter = RecursiveCharacterTextSplitter(
    chunk_size=1500,   # maior = mais contexto por chunk
    chunk_overlap=300,
)
```

### Usar Claude (Anthropic) como LLM
```bash
pip install langchain-anthropic
```
```python
from langchain_anthropic import ChatAnthropic
llm = ChatAnthropic(model="claude-3-5-haiku-20241022")
```

---

## 💰 Estimativa de Custo (OpenAI)

| Etapa | Modelo | Custo estimado |
|---|---|---|
| Indexar 200 pgs de PDF | text-embedding-3-small | ~$0.02 |
| Por pergunta respondida | gpt-4o-mini | ~$0.001 |

---

## 🙏 Sugestões de documentos para indexar

- Declaração de Fé das Assembleias de Deus no Brasil
- História das Assembleias de Deus no Brasil (Bernardo Johnson / Lewi Pethrus)
- Estatuto da AD Templo Central
- Sermões e estudos bíblicos em texto
- Apostilas de escola bíblica dominical
