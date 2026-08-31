# TROUBLESHOOTING.md — Problemas Comuns e Soluções

## 🔴 Erros de Inicialização

### `ModuleNotFoundError: No module named 'langchain_ollama'`
```bash
# Dependências não instaladas
pip install -r requirements.txt

# Ou reinstale limpo
rm -rf venv && python -m venv venv && source venv/bin/activate && pip install -r requirements.txt
```

### `ImportError: cannot import name 'ChatOllama' from 'langchain_ollama'`
```bash
# Versão incompatível - atualize
pip install -U langchain-ollama langchain-openai langchain-community
```

### `FileNotFoundError: [Errno 2] No such file or directory: 'data/vectorstore/index.faiss'`
```bash
# Vectorstore não existe ainda - rode rebuild
python src/chatbot.py --rebuild

# Ou na web: Sidebar → "🔄 Reprocessar documentos"
```

---

## 🟡 Erros de Embeddings / Ollama

### `Connection refused: http://localhost:11434`
```
Ollama não está rodando.
```
**Solução:**
```bash
# Terminal separado
ollama serve

# Verifique se responde
curl http://localhost:11434/api/tags
```

### `Error: model 'nomic-embed-text' not found`
```
Modelo de embedding não baixado.
```
**Solução:**
```bash
ollama pull nomic-embed-text

# Verifique instalados
ollama list
```

### `Timeout` ao gerar embeddings
```
Documentos muitos grandes ou Ollama sem GPU.
```
**Soluções:**
```bash
# Aumente timeout no .env (se suportado)
# Ou reduza chunk_size em split_documents()
# chunk_size=500  # Menor = mais rápido por chunk

# Use GPU se disponível
OLLAMA_NUM_GPU=1 ollama serve  # Linux com NVIDIA
```

### Embeddings OpenAI falham
```
openai.RateLimitError / AuthenticationError
```
**Solução:**
```bash
# Verifique chave no .env
grep OPENAI_API_KEY .env

# Verifique créditos: https://platform.openai.com/usage
# Modelo de embedding correto:
OPENAI_EMBED_MODEL=text-embedding-3-small
```

---

## 🟠 Erros de LLM / Geração de Resposta

### `openai.RateLimitError` / `openai.APIError` (OpenRouter)
```
Sem créditos ou limite de rate atingido.
```
**Solução:**
```bash
# Verifique créditos gratuitos: https://openrouter.ai/credits
# Modelos :free têm limite diário
# Troque modelo no sidebar ou .env:
OPENROUTER_MODEL=microsoft/phi-3.5-mini-128k-instruct:free
```

### `ollama: model 'llama3.2:3b' not found`
```
Modelo LLM não baixado no Ollama.
```
**Solução:**
```bash
ollama pull llama3.2:3b
# Ou use modelo que tem:
ollama list
```

### Resposta vazia / "Não encontrei informação"
```
Retriever não achou chunks relevantes.
```
**Diagnóstico:**
```bash
# Teste busca direta
venv/bin/python -c "
from chatbot import load_vectorstore, get_embeddings
vs = load_vectorstore(get_embeddings())
docs = vs.similarity_search('sua pergunta', k=5)
for d in docs:
    print(f'[{d.metadata.get(\"categoria\")}] {d.page_content[:100]}...')
"
```

**Soluções:**
- Aumente `TOP_K` no `.env` (padrão 5 → tente 8-10)
- Verifique se documentos têm conteúdo relevante
- Reduza `chunk_size` para mais granularidade

### Alucinação (resposta inventada)
```
LLM ignora contexto e "alucina".
```
**Soluções:**
- Baixe `TEMPERATURE=0.1` no `.env` (padrão 0.2)
- Verifique `SYSTEM_TEMPLATE` em `chatbot.py` - diretriz "baseie nos documentos"
- Adicione few-shot examples no prompt se necessário

---

## 🔵 Erros de Interface (Streamlit)

### `st.chat_input` não aparece / trava
```
Script rodando em loop ou erro silencioso.
```
**Solução:**
```bash
# Verifique logs no terminal do streamlit
# Ctrl+C e rode novamente
streamlit run src/app.py
```

### Sidebar não mostra nova categoria
```
CATEGORIAS_DOCS carregada no import - precisa reiniciar.
```
**Solução:**
```bash
# Reinicie Streamlit (Ctrl+C + streamlit run src/app.py)
# Não basta clicar "Reprocessar"
```

### "Nenhum documento em /docs" mas arquivos existem
```
DOCS_DIR aponta pro lugar errado ou extensão não suportada.
```
**Diagnóstico:**
```bash
# Verifique caminho
venv/bin/python -c "
from pathlib import Path
from chatbot import DOCS_DIR, TOPICOS_DIR
print(f'DOCS_DIR: {DOCS_DIR}')
print(f'TOPICOS_DIR: {TOPICOS_DIR}')
print(f'Existe: {TOPICOS_DIR.exists()}')
for p in TOPICOS_DIR.iterdir():
    if p.is_dir():
        print(f'  {p.name}/: {list(p.glob(\"*.pdf\"))}')
"
```

### Fontes não mostram categoria `[Categoria]`
```
Metadados não propagados ou chave errada.
```
**Verifique:**
```python
# No ChatChain.invoke(), source_docs vem do retriever
# O retriever usa vectorstore com metadados originais
# Confirme no rebuild:
# "  ✓ N chunks criados de M documentos"
```

---

## 🟣 Performance / Memória

### `MemoryError` / `OOM` ao construir vectorstore
```
Muitos documentos / chunks para RAM disponível.
```
**Soluções:**
```bash
# Reduza chunk_size (mais chunks = mais vetores = MAIS RAM)
# Aumente chunk_size (menos chunks = MENOS RAM)
# chunk_size=1500 em split_documents()

# Ou processe em batches (requer refatoração)
```

### Busca lenta (>5s)
```
FAISS em CPU, muitos vetores, ou embeddings lentos.
```
**Soluções:**
```bash
# FAISS já é otimizado em C++
# Verifique se índice foi salvo corretamente (index.faiss + index.pkl)

# Use MMR (já é padrão) - mais lento que similarity mas melhor qualidade
# Para speed: search_type="similarity" (menos diverso, mais rápido)

# Cache de embeddings: evite re-embeddar docs inalterados
```

### Streamlit recarrega toda hora
```
Session state perdido ou script re-executando.
```
**Solução:**
```python
# Use st.session_state corretamente (já implementado)
# Evite st.experimental_rerun() desnecessário
# Widgets com keys estáveis
```

---

## ⚫ Erros de Dados / Documentos

### PDF não carrega / texto vazio
```
PDF é imagem (scanned) ou protegido.
```
**Solução:**
```bash
# Teste extração
venv/bin/python -c "
from langchain_community.document_loaders import PyPDFLoader
docs = PyPDFLoader('docs/topicos/.../arquivo.pdf').load()
print(f'Páginas: {len(docs)}')
print(f'Primeira página: {docs[0].page_content[:200]}')
"

# Se vazio: use OCR (Tesseract) ou converta para texto antes
```

### DOCX não carrega
```
python-docx ou docx2txt falhou.
```
**Solução:**
```bash
# Teste ambos
venv/bin/python -c "
from langchain_community.document_loaders import Docx2txtLoader
docs = Docx2txtLoader('arquivo.docx').load()
print(docs[0].page_content[:200])
"
```

### Caracteres estranhos / encoding
```
PDF com encoding não-UTF8.
```
**Solução:**
- `pypdf` lida bem na maioria dos casos
- Se persistir: converta PDF → TXT com `pdftotext` (poppler-utils) antes

---

## 🟤 Configuração / Ambiente

### `.env` não lido
```
python-dotenv não carrega por caminho errado.
```
**Verifique:**
```bash
# load_dotenv() sem argumento = procura .env no CWD
# Rode do root do projeto:
cd /home/josias/Projetos/ia-igreja
streamlit run src/app.py

# Não de dentro de src/
```

### Variável de ambiente não pega
```
Typo no nome ou prioridade de provedor.
```
**Debug:**
```bash
venv/bin/python -c "
import os
from dotenv import load_dotenv
load_dotenv()
print('OPENROUTER:', bool(os.getenv('OPENROUTER_API_KEY')))
print('OPENAI:', bool(os.getenv('OPENAI_API_KEY')))
print('OLLAMA_URL:', os.getenv('OLLAMA_BASE_URL'))
"
```

### Permissão negada em `data/vectorstore/`
```
Pasta criada como root ou usuário diferente.
```
**Solução:**
```bash
sudo chown -R $USER:$USER data/vectorstore/
# Ou delete e deixe recriar
rm -rf data/vectorstore
```

---

## 🆘 Checklist de Emergência (Nada Funciona)

1. **Limpeza total:**
   ```bash
   rm -rf venv data/vectorstore
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Ollama básico:**
   ```bash
   ollama serve &
   ollama pull nomic-embed-text
   ollama pull llama3.2:3b
   ```

3. **Config mínima (.env):**
   ```bash
   # Apenas isso para modo 100% local
   OLLAMA_BASE_URL=http://localhost:11434
   OLLAMA_LLM_MODEL=llama3.2:3b
   OLLAMA_EMBED_MODEL=nomic-embed-text
   TEMPERATURE=0.2
   TOP_K=5
   ```

4. **Documento teste:**
   ```bash
   mkdir -p docs/topicos/teste
   echo "Jesus Cristo é o Senhor." > docs/topicos/teste/teste.txt
   ```

5. **Rebuild + teste:**
   ```bash
   python src/chatbot.py --rebuild
   # Pergunte: "Quem é Jesus?"
   ```

6. **Se funcionar → Web:**
   ```bash
   streamlit run src/app.py
   ```

---

## 📞 Onde Pedir Ajuda

- **Issues do repo**: Bugs, feature requests
- **Discord/Slack da equipe**: Dúvidas rápidas
- **Docs oficiais**: Links em `DEVELOPMENT.md`

---

*Última atualização: 2026-08-30*
*Mantenha este arquivo atualizado ao encontrar novos problemas!*