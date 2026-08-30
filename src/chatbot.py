"""
Chatbot RAG - Assembleia de Deus Templo Central
Usa LangChain v1.x (LCEL) + FAISS + Ollama (local/gratuito) para responder
perguntas sobre a declaração de fé e história da AD.
100% gratuito — nenhuma API key necessária!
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
from langchain_ollama import OllamaEmbeddings, ChatOllama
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

# Modelo padrão — pode ser sobrescrito via env ou parâmetro
DEFAULT_LLM_MODEL = os.getenv("OLLAMA_LLM_MODEL", "llama3.2:3b")
DEFAULT_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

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
    """Carrega todos os documentos da pasta /docs."""
    documents = []
    loaders = {
        "**/*.pdf": PyPDFLoader,
        "**/*.txt": TextLoader,
        "**/*.docx": Docx2txtLoader,
    }

    for glob_pattern, LoaderClass in loaders.items():
        loader = DirectoryLoader(
            str(DOCS_DIR),
            glob=glob_pattern,
            loader_cls=LoaderClass,
            show_progress=True,
            use_multithreading=True,
        )
        try:
            docs = loader.load()
            documents.extend(docs)
            print(f"  ✓ {len(docs)} arquivos carregados ({glob_pattern})")
        except Exception as e:
            print(f"  ⚠ Erro ao carregar {glob_pattern}: {e}")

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

def get_embeddings(embed_model: str = DEFAULT_EMBED_MODEL):
    """Retorna instância de embeddings Ollama."""
    return OllamaEmbeddings(
        model=embed_model,
        base_url=OLLAMA_BASE_URL,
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


def build_chain(vectorstore, llm_model: str = DEFAULT_LLM_MODEL):
    """
    Monta a cadeia RAG usando LCEL (LangChain Expression Language).
    Retorna um objeto chain com método invoke({question, chat_history}) e
    um retriever separado para capturar source_documents.
    """
    llm = ChatOllama(
        model=llm_model,
        base_url=OLLAMA_BASE_URL,
        temperature=0.3,
        num_predict=1024,
    )

    retriever = vectorstore.as_retriever(
        search_type="mmr",
        search_kwargs={"k": 5, "fetch_k": 10},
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
        def __init__(self):
            self.chat_history = []
            self._retriever = retriever
            self._chain = rag_chain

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

    return ChatChain()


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
    print("  🕊️  Assistente AD Templo Central  (Ollama local)")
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

def main(rebuild: bool = False, llm_model: str = DEFAULT_LLM_MODEL,
         embed_model: str = DEFAULT_EMBED_MODEL):
    print(f"\n🤖 LLM  : {llm_model}  (via Ollama local)")
    print(f"🔢 Embed: {embed_model}  (via Ollama local)")
    print(f"🌐 URL  : {OLLAMA_BASE_URL}\n")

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
    chain = build_chain(vectorstore, llm_model)

    run_cli(chain)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Chatbot AD Templo Central (Ollama local)")
    parser.add_argument(
        "--rebuild",
        action="store_true",
        help="Reconstrói o vectorstore mesmo se já existir",
    )
    parser.add_argument(
        "--llm",
        default=DEFAULT_LLM_MODEL,
        help=f"Modelo LLM Ollama (padrão: {DEFAULT_LLM_MODEL})",
    )
    parser.add_argument(
        "--embed",
        default=DEFAULT_EMBED_MODEL,
        help=f"Modelo de embeddings Ollama (padrão: {DEFAULT_EMBED_MODEL})",
    )
    args = parser.parse_args()
    main(rebuild=args.rebuild, llm_model=args.llm, embed_model=args.embed)
