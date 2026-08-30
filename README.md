# 🕊️ Chatbot AD Templo Central

Assistente inteligente com **RAG (Retrieval-Augmented Generation)** para responder perguntas
sobre a doutrina, declaração de fé e história da Assembleia de Deus.

**Suporta três provedores (detecção automática):**
- 🟢 **Ollama** (100% local, gratuito, sem API key)
- 🔵 **OpenAI** (ChatGPT mini via API)
- 🟣 **OpenRouter** (modelos gratuitos via API — centenas de IAs sem custo!)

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
- **Opção C (OpenRouter)**: Conta gratuita em [OpenRouter](https://openrouter.ai) + [Ollama](https://ollama.com) instalado (para embeddings locais)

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
#   Opção C — OpenRouter: descomente OPENROUTER_API_KEY (modelos gratuitos!)
#
# ⚡ Prioridade automática: OpenRouter > OpenAI > Ollama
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
[LLM + contexto]           ←── Ollama, OpenAI ou OpenRouter (gratuito!)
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

# Para OpenRouter (modelos gratuitos!)
OPENROUTER_MODEL=meta-llama/llama-3.2-3b-instruct:free
```

### Ajustar o tamanho dos chunks
```python
splitter = RecursiveCharacterTextSplitter(
    chunk_size=1500,   # maior = mais contexto por chunk
    chunk_overlap=300,
)
```

---

## 🟣 OpenRouter — Modelos Gratuitos

O [OpenRouter](https://openrouter.ai) é um gateway que unifica dezenas de APIs de IA.
Com uma única chave, você acessa **centenas de modelos gratuitos**!

### Modelos gratuitos recomendados

| Modelo | ID no OpenRouter | Dica |
|---|---|---|
| 🦙 **Llama 3.2 3B** | `meta-llama/llama-3.2-3b-instruct:free` | Padrão, rápido e leve |
| 🧠 **Phi-3.5 Mini** | `microsoft/phi-3.5-mini-128k-instruct:free` | Ótimo para contexto longo |
| ⚡ **Gemma 2 2B** | `google/gemma-2-2b-it:free` | Muito rápido |
| 🎯 **Mistral 7B** | `mistralai/mistral-7b-instruct:free` | Mais preciso |
| 🐬 **Dolphin 3.0 8B** | `cognitivecomputations/dolphin3.0-llama3.1-8b:free` | Melhor qualidade gratuita |

> 🔍 Veja a lista completa em: [openrouter.ai/models?order=free](https://openrouter.ai/models?order=free)

### Como usar OpenRouter

```bash
# 1. Crie sua chave gratuita em https://openrouter.ai/keys
# 2. Edite o .env:
OPENROUTER_API_KEY=sk-or-sua-chave-aqui
OPENROUTER_MODEL=meta-llama/llama-3.2-3b-instruct:free

# 3. Certifique-se de que o Ollama está rodando (para embeddings locais):
ollama serve
ollama pull nomic-embed-text

# 4. Execute normalmente:
streamlit run src/app.py
```

> 💡 **Embeddings gratuitos**: mesmo usando OpenRouter, os embeddings dos documentos
> são gerados localmente pelo Ollama (modelo `nomic-embed-text`) — 100% gratuito!

---

## 💰 Estimativa de Custo

| Provedor | Custo |
|---|---|
| 🟢 **Ollama** | **Zero** — 100% local e gratuito |
| 🟣 **OpenRouter** | **Zero** — modelos gratuitos disponíveis |
| 🔵 **OpenAI** | ~$0.001 por pergunta (gpt-4o-mini) |

## 🙏 Sugestões de documentos para indexar

- Declaração de Fé das Assembleias de Deus no Brasil
- História das Assembleias de Deus no Brasil (Bernardo Johnson / Lewi Pethrus)
- Estatuto da AD Templo Central
- Sermões e estudos bíblicos em texto
- Apostilas de escola bíblica dominical

---

## 👥 Equipe

### Francisco Josias da Silva Batista

[Leia em Português](README.pt-BR.md)

**Blockchain Developer & Protocol Engineer | Java & Spring Boot Backend Specialist**

Sou estudante de Engenharia de Software na **Universidade Federal do Ceará (UFC Quixadá)** e **Desenvolvedor Residente Web 3.0 na iRede**. Baseado em Quixadá, Ceará, Brasil, especializado em engenharia de protocolos descentralizados, Smart Contracts de alta segurança e microsserviços backend escaláveis.

Meu foco técnico principal está em **Solidity (EVM)**, **Rust & Soroban (Stellar Network)**, **Zero-Knowledge proofs (Noir)**, **Foundry**, **DeFi Primitives** e arquiteturas **Java 17/21 (Spring Boot)**.

#### 🌐 Links

- 🌐 **Portfólio:** [josias-batista-portfolio.vercel.app](https://josias-batista-portfolio.vercel.app/)
- 💼 **LinkedIn:** [linkedin.com/in/josias-batista](https://www.linkedin.com/in/josias-batista/)
- 📁 **GitHub:** [github.com/josiasdev](https://github.com/josiasdev)
- ✉️ **Email:** [josiasmartins098@gmail.com](mailto:josiasmartins098@gmail.com)
- 📍 **Localização:** Quixadá, Ceará, Brasil

#### 🛠️ Tech Stack

- **Web3 & Blockchain:** Solidity (EVM), Rust, Soroban (Stellar), Noir (ZK Proofs), Foundry, Hardhat, DeFi
- **Backend:** Java 17/21, Spring Boot, Node.js, NestJS, TypeScript, Python (RAG / AI Agents), RabbitMQ
- **Banco de Dados & DevOps:** PostgreSQL, MySQL, MongoDB, Docker, Git, GitHub Actions, Linux
- **Metodologias:** Scrum, Kanban, Clean Architecture, DDD

#### 🏆 Hackathons & Prêmios

- 🥇 **PULSO Hackathon (Stellar 2026)** — Projeto COINCONUT
- 🥈 **UNICEF Youth Challenge Blockchain 2026** — Projeto EloCiv
- 🏅 **Hack Meridian 2025 (Stellar)** — Projeto SyloPay
- 🥉 **HackaLedger XRPL 2024** — 3º Lugar Web 3

---

### Samuel Santos

[GitHub](https://github.com/Sammuelsantoos)
