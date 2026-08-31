"""
Chatbot RAG - Assembleia de Deus Templo Central
Usa LangChain (LCEL) + FAISS para responder perguntas sobre a
declaração de fé e história da AD.

Suporta três provedores:
  - Ollama (local/gratuito): sem API key, 100% local
  - OpenAI (ChatGPT mini): precisa de OPENAI_API_KEY no .env
  - OpenRouter (modelos gratuitos): precisa de OPENROUTER_API_KEY no .env
"""

import os
from pathlib import Path
from langchain_community.document_loaders import (
    PyPDFLoader,
    TextLoader,
    DirectoryLoader,
    Docx2txtLoader,
)
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough, RunnableLambda
from langchain_core.messages import HumanMessage, AIMessage
from dotenv import load_dotenv

# Carrega variáveis do arquivo .env na raiz do projeto
load_dotenv()


# ─── Configurações ───────────────────────────────────────────────────────────

DOCS_DIR = Path(__file__).parent.parent / "docs"
VECTORSTORE_DIR = Path(__file__).parent.parent / "data" / "vectorstore"
VECTORSTORE_DIR.mkdir(parents=True, exist_ok=True)

# ─── Detecção automática do provedor ───────────────────────────
# Prioridade: OpenRouter > OpenAI > Ollama
USE_OPENROUTER = bool(os.getenv("OPENROUTER_API_KEY"))
USE_OPENAI = bool(os.getenv("OPENAI_API_KEY")) and not USE_OPENROUTER

# ─── Ollama ───
OLLAMA_LLM_MODEL = os.getenv("OLLAMA_LLM_MODEL", "llama3.2:3b")
OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

# ─── OpenAI ───
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
OPENAI_EMBED_MODEL = os.getenv("OPENAI_EMBED_MODEL", "text-embedding-3-small")

# ─── OpenRouter ───
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "meta-llama/llama-3.2-3b-instruct:free")
# OpenRouter não tem API de embeddings → usa Ollama local (gratuito)
OPENROUTER_EMBED_MODEL = os.getenv("OPENROUTER_EMBED_MODEL", "nomic-embed-text")

# ─── Gerais ───
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.2"))
TOP_K = int(os.getenv("TOP_K", "5"))

# ─── Categorias de Documentos (descoberta dinâmica) ───
TOPICOS_DIR = DOCS_DIR / "topicos"

def descobrir_categorias() -> dict:
    """Descobre pastas em docs/topicos/ e mapeia para categoria_id -> nome_amigavel."""
    categorias = {}
    if TOPICOS_DIR.exists():
        for pasta in sorted(TOPICOS_DIR.iterdir()):
            if pasta.is_dir():
                # Converte nome da pasta para título amigável
                nome_amigavel = pasta.name.replace("-", " ").replace("_", " ").title()
                categorias[pasta.name] = nome_amigavel
    return categorias

CATEGORIAS_DOCS = descobrir_categorias()

# Nome legível do provedor para exibição
if USE_OPENROUTER:
    PROVIDER_NAME = "OpenRouter"
elif USE_OPENAI:
    PROVIDER_NAME = "OpenAI"
else:
    PROVIDER_NAME = "Ollama"

# Prompt do sistema
SYSTEM_TEMPLATE = """Você é um assistente teológico da Assembleia de Deus Templo Central.
Seu papel é responder perguntas sobre a fé, doutrina e história da Assembleia de Deus
com base nos documentos oficiais fornecidos.

Diretrizes:
- Responda sempre em português, de forma clara, respeitosa e edificante
- Baseie suas respostas nos documentos fornecidos (Declaração de Fé, história da AD)
- Se a informação não estiver nos documentos, diga honestamente que não encontrou
- Cite o contexto bíblico quando relevante
- Mantenha um tom pastoral e acolhedor

Contexto dos documentos:
{context}"""


# ─── Loader de Documentos ────────────────────────────────────────────────────


def load_documents():
    """Carrega todos os documentos da pasta /docs organizados por categoria."""
    documents = []
    loaders = {
        "*.pdf": PyPDFLoader,
        "*.txt": TextLoader,
        "*.docx": Docx2txtLoader,
    }

    # Carrega de cada categoria (pasta em docs/topicos/)
    for categoria_id, nome_amigavel in CATEGORIAS_DOCS.items():
        pasta_path = TOPICOS_DIR / categoria_id
        if not pasta_path.exists():
            continue

        for glob_pattern, LoaderClass in loaders.items():
            loader = DirectoryLoader(
                str(pasta_path),
                glob=glob_pattern,
                loader_cls=LoaderClass,
                show_progress=True,
                use_multithreading=True,
            )
            try:
                docs = loader.load()
                # Injeta metadados de categoria
                for doc in docs:
                    doc.metadata["categoria"] = categoria_id
                    doc.metadata["categoria_nome"] = nome_amigavel
                documents.extend(docs)
                print(f"  ✓ {len(docs)} arquivos ({categoria_id}/{glob_pattern})")
            except Exception as e:
                print(f"  ⚠ Erro ao carregar {categoria_id}/{glob_pattern}: {e}")

    return documents


def split_documents(documents):
    """Divide documentos em chunks para o vectorstore."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,        # ~1000 caracteres por chunk
        chunk_overlap=200,      # 200 de sobreposição para manter contexto
        separators=["\n\n", "\n", ".", "!", "?", ",", " "],
    )
    chunks = splitter.split_documents(documents)
    print(f"  ✓ {len(chunks)} chunks criados de {len(documents)} documentos")
    return chunks


# ─── Vectorstore ─────────────────────────────────────────────────────────────

def get_embeddings(embed_model: str = None):
    """Retorna instância de embeddings conforme o provedor configurado.
    OpenRouter não tem API de embeddings → usa Ollama local (gratuito)."""
    if USE_OPENAI:
        from langchain_openai import OpenAIEmbeddings
        model = embed_model or OPENAI_EMBED_MODEL
        return OpenAIEmbeddings(
            model=model,
            api_key=OPENAI_API_KEY,
        )
    # Ollama (local) — usado tanto no modo Ollama quanto no OpenRouter
    from langchain_ollama import OllamaEmbeddings
    model = embed_model or (OPENROUTER_EMBED_MODEL if USE_OPENROUTER else OLLAMA_EMBED_MODEL)
    base_url = OLLAMA_BASE_URL
    return OllamaEmbeddings(
        model=model,
        base_url=base_url,
    )


def build_vectorstore(chunks, embeddings):
    """Cria e salva o vectorstore FAISS."""
    print("  Gerando embeddings e construindo índice FAISS...")
    vectorstore = FAISS.from_documents(chunks, embeddings)
    vectorstore.save_local(str(VECTORSTORE_DIR))
    print(f"  ✓ Vectorstore salvo em {VECTORSTORE_DIR}")
    return vectorstore


def load_vectorstore(embeddings):
    """Carrega vectorstore existente do disco."""
    index_file = VECTORSTORE_DIR / "index.faiss"
    if not index_file.exists():
        return None
    vectorstore = FAISS.load_local(
        str(VECTORSTORE_DIR),
        embeddings,
        allow_dangerous_deserialization=True,
    )
    print(f"  ✓ Vectorstore carregado ({VECTORSTORE_DIR})")
    return vectorstore


# ─── Chain RAG (LCEL — LangChain v1.x) ───────────────────────────────────────

def format_docs(docs):
    """Formata lista de documentos em texto único para o contexto."""
    return "\n\n".join(doc.page_content for doc in docs)


def build_chain(vectorstore, llm_model: str = None, categoria_filtro: str = None):
    """
    Monta a cadeia RAG usando LCEL (LangChain Expression Language).
    Suporta Ollama (local), OpenAI (ChatGPT mini) ou OpenRouter conforme .env.
    Retorna um objeto chain com método invoke({question, chat_history}) e
    um retriever separado para capturar source_documents.
    """
    if USE_OPENROUTER:
        from langchain_openai import ChatOpenAI
        model = llm_model or OPENROUTER_MODEL
        llm = ChatOpenAI(
            model=model,
            temperature=TEMPERATURE,
            api_key=OPENROUTER_API_KEY,
            base_url=OPENROUTER_BASE_URL,
            max_tokens=1024,
            default_headers={
                "HTTP-Referer": "https://github.com/josiasdev/chatbot-igreja",
                "X-Title": "Chatbot AD Templo Central",
            },
        )
        provider_label = "OpenRouter"
    elif USE_OPENAI:
        from langchain_openai import ChatOpenAI
        model = llm_model or OPENAI_MODEL
        llm = ChatOpenAI(
            model=model,
            temperature=TEMPERATURE,
            api_key=OPENAI_API_KEY,
            max_tokens=1024,
        )
        provider_label = "OpenAI"
    else:
        from langchain_ollama import ChatOllama
        model = llm_model or OLLAMA_LLM_MODEL
        llm = ChatOllama(
            model=model,
            base_url=OLLAMA_BASE_URL,
            temperature=TEMPERATURE,
            num_predict=1024,
        )
        provider_label = "Ollama"

    search_kwargs = {"k": TOP_K, "fetch_k": 10}
    if categoria_filtro:
        search_kwargs["filter"] = {"categoria": categoria_filtro}

    retriever = vectorstore.as_retriever(
        search_type="mmr",
        search_kwargs=search_kwargs,
    )

    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_TEMPLATE),
        MessagesPlaceholder(variable_name="chat_history"),
        ("human", "{question}"),
    ])

    # Chain principal: retorna só o texto
    rag_chain = (
        RunnablePassthrough.assign(
            context=lambda x: format_docs(retriever.invoke(x["question"]))
        )
        | prompt
        | llm
        | StrOutputParser()
    )

    # Wrapper que armazena histórico e documentos recuperados
    class ChatChain:
        def __init__(self, categoria_filtro: str = None):
            self.chat_history = []
            self._retriever = retriever
            self._chain = rag_chain
            self.categoria_filtro = categoria_filtro

        def invoke(self, inputs: dict) -> dict:
            question = inputs["question"]

            # Busca documentos para expor como source_documents
            source_docs = self._retriever.invoke(question)

            # Executa chain com histórico
            answer = self._chain.invoke({
                "question": question,
                "chat_history": self.chat_history,
            })

            # Atualiza histórico (mantém últimas 5 trocas = 10 mensagens)
            self.chat_history.append(HumanMessage(content=question))
            self.chat_history.append(AIMessage(content=answer))
            if len(self.chat_history) > 10:
                self.chat_history = self.chat_history[-10:]

            return {
                "answer": answer,
                "source_documents": source_docs,
            }

        def clear_memory(self):
            self.chat_history = []

    return ChatChain(categoria_filtro=categoria_filtro)


# ─── Interface CLI ────────────────────────────────────────────────────────────

LOGO_PATH = Path(__file__).parent / "assets" / "logo.jpg"


def print_logo_ascii(width: int = 36):
    """Exibe a logo como ASCII art colorido no terminal via Pillow."""
    if not LOGO_PATH.exists():
        return
    try:
        from PIL import Image
        img = Image.open(LOGO_PATH).convert("RGB")
        # Mantém proporção: cada char terminal ≈ 2x mais alto que largo
        ratio = img.height / img.width
        height = max(1, int(width * ratio * 0.45))
        img = img.resize((width, height), Image.LANCZOS)
        chars = " .:-=+*#%@"
        lines = []
        for y in range(img.height):
            row = ""
            for x in range(img.width):
                r, g, b = img.getpixel((x, y))
                # Símbolo de brilho
                brightness = (0.299 * r + 0.587 * g + 0.114 * b) / 255
                ch = chars[int(brightness * (len(chars) - 1))]
                # Cor ANSI truecolor
                row += f"\033[38;2;{r};{g};{b}m{ch}\033[0m"
            lines.append(row)
        print()
        for line in lines:
            print("  " + line)
    except Exception:
        pass  # Silencia erros — logo é opcional no CLI


def run_cli(chain):
    """Loop interativo no terminal."""
    print_logo_ascii()
    print("\n" + "="*60)
    print(f"  🕊️  Assistente AD Templo Central  ({PROVIDER_NAME})")
    print("  Digite 'sair' para encerrar | 'limpar' para resetar")
    print("="*60 + "\n")

    while True:
        try:
            question = input("Você: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nAté logo! 🙏")
            break

        if not question:
            continue
        if question.lower() in ("sair", "exit", "quit"):
            print("Até logo! 🙏")
            break
        if question.lower() == "limpar":
            chain.clear_memory()
            print("🔄 Histórico limpo.\n")
            continue

        try:
            result = chain.invoke({"question": question})
            answer = result["answer"]
            sources = result.get("source_documents", [])

            print(f"\nAssistente: {answer}\n")

            # Mostra fontes únicas
            if sources:
                seen = set()
                refs = []
                for doc in sources:
                    src = doc.metadata.get("source", "")
                    page = doc.metadata.get("page", "")
                    key = f"{src}:{page}"
                    if key not in seen and src:
                        seen.add(key)
                        label = Path(src).name
                        refs.append(f"{label}" + (f" (p.{page+1})" if page != "" else ""))
                if refs:
                    print(f"📖 Fontes: {' | '.join(refs)}\n")

        except Exception as e:
            print(f"⚠ Erro: {e}\n")


# ─── Entrypoint ───────────────────────────────────────────────────────────────

def main(rebuild: bool = False, llm_model: str = None,
         embed_model: str = None):
    if USE_OPENROUTER:
        llm = llm_model or OPENROUTER_MODEL
        emb = embed_model or OPENROUTER_EMBED_MODEL
    elif USE_OPENAI:
        llm = llm_model or OPENAI_MODEL
        emb = embed_model or OPENAI_EMBED_MODEL
    else:
        llm = llm_model or OLLAMA_LLM_MODEL
        emb = embed_model or OLLAMA_EMBED_MODEL
    print(f"\n🤖 LLM  : {llm}  (via {PROVIDER_NAME})")
    print(f"🔢 Embed: {emb}  (via {'Ollama local' if USE_OPENROUTER else PROVIDER_NAME})")
    if not USE_OPENAI and not USE_OPENROUTER:
        print(f"🌐 URL  : {OLLAMA_BASE_URL}")
    print()

    embeddings = get_embeddings(embed_model)

    # Tenta carregar vectorstore existente
    vectorstore = None if rebuild else load_vectorstore(embeddings)

    if vectorstore is None:
        print("\n📂 Carregando documentos...")
        docs = load_documents()
        if not docs:
            raise FileNotFoundError(
                f"Nenhum documento encontrado em {DOCS_DIR}.\n"
                "Coloque PDFs/TXTs/DOCXs na pasta docs/ e execute novamente."
            )
        print("\n✂️  Dividindo em chunks...")
        chunks = split_documents(docs)
        print("\n🔢 Construindo vectorstore...")
        vectorstore = build_vectorstore(chunks, embeddings)

    print("\n⚙️  Montando chain RAG...")
    chain = build_chain(vectorstore, llm_model, categoria_filtro=None)

    run_cli(chain)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Chatbot AD Templo Central")
    parser.add_argument(
        "--rebuild",
        action="store_true",
        help="Reconstrói o vectorstore mesmo se já existir",
    )
    parser.add_argument(
        "--llm",
        default=None,
        help=f"Modelo LLM (padrão: {OPENROUTER_MODEL if USE_OPENROUTER else OPENAI_MODEL if USE_OPENAI else OLLAMA_LLM_MODEL})",
    )
    parser.add_argument(
        "--embed",
        default=None,
        help=f"Modelo de embeddings (padrão: {OPENROUTER_EMBED_MODEL if USE_OPENROUTER else OPENAI_EMBED_MODEL if USE_OPENAI else OLLAMA_EMBED_MODEL})",
    )
    args = parser.parse_args()
    main(rebuild=args.rebuild, llm_model=args.llm, embed_model=args.embed)
