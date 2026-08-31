# DEVELOPMENT.md — Guia de Desenvolvimento

## 🚀 Setup Inicial

```bash
# 1. Clone
git clone <repo-url> ia-igreja
cd ia-igreja

# 2. Ambiente virtual
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# 3. Dependências
pip install -r requirements.txt

# 4. Configuração
cp .env.example .env
# Edite .env com sua chave (OpenRouter recomendado - gratuito)

# 5. Ollama (para embeddings locais - necessário mesmo com OpenRouter)
# Instale: https://ollama.com
ollama serve
ollama pull nomic-embed-text
# Opcional: modelos LLM locais
ollama pull llama3.2:3b
ollama pull llama3.1:8b

# 6. Documentos
# Coloque PDFs em docs/topicos/<categoria>/
# Ex: docs/topicos/identidade-ad/declaracao_de_fe.pdf

# 7. Execute
streamlit run src/app.py
# Acesse http://localhost:8501
```

---

## 🔄 Workflow de Desenvolvimento

### Adicionar Documentos
```bash
# 1. Coloque arquivos em docs/topicos/<nova-ou-existente>/
# 2. Reprocesse (duas opções):
#    A) Web: Sidebar → "🔄 Reprocessar documentos"
#    B) CLI: python src/chatbot.py --rebuild
```

### Testar Mudanças no Core (`chatbot.py`)
```bash
# Teste rápido CLI
python src/chatbot.py --rebuild
# Digite perguntas, verifique fontes e categorias

# Teste web
streamlit run src/app.py
```

### Debug de Embeddings
```bash
# Verifique se Ollama responde
curl http://localhost:11434/api/tags
ollama run nomic-embed-text "teste de embedding"

# Teste embeddings via Python
venv/bin/python -c "
from chatbot import get_embeddings
emb = get_embeddings()
vec = emb.embed_query('teste')
print(f'Dimensão: {len(vec)}')  # Deve ser 768 para nomic-embed-text
"
```

### Logs Detalhados
```bash
# CLI mostra logs de carregamento
python src/chatbot.py --rebuild 2>&1 | tee rebuild.log

# Streamlit: logs no terminal onde rodou o comando
```

---

## 🧪 Testes Manuais (Checklist)

### Após Mudanças em `load_documents()`
- [ ] `python src/chatbot.py --rebuild` roda sem erros
- [ ] Logs mostram categorias corretas: `✓ N arquivos (categoria/glob)`
- [ ] Metadados `categoria` e `categoria_nome` injetados
- [ ] Web: Sidebar mostra nova categoria no selectbox "Buscar em:"

### Após Mudanças em `build_chain()` / Retriever
- [ ] Filtro "Todas" retorna resultados de todas as categorias
- [ ] Filtro "Identidade Ad" retorna só dessa categoria
- [ ] Fontes na resposta mostram badge `[Identidade Ad]`
- [ ] Header mostra "Filtrando por: **Identidade Ad**" quando ativo

### Após Mudanças em Modelos/Embeddings
- [ ] Troca de modelo LLM no sidebar funciona sem rebuild
- [ ] Troca de embedding força rebuild automático
- [ ] OpenRouter: headers `HTTP-Referer` e `X-Title` enviados
- [ ] Ollama: `num_predict=1024` respeitado

---

## 🐛 Debugging Comum

### "Nenhum documento encontrado"
```bash
# Verifique estrutura
find docs/topicos -name "*.pdf" | head -20

# Verifique permissões
ls -la docs/topicos/
```

### Erro de Embedding Ollama
```
⚠ Erro ao carregar ...: Connection refused
```
```bash
# Ollama não está rodando
ollama serve

# Ou URL errada no .env
OLLAMA_BASE_URL=http://localhost:11434
```

### Erro OpenRouter
```
Error code: 401 - Invalid API key
```
```bash
# Verifique .env
grep OPENROUTER_API_KEY .env
# Chave deve começar com sk-or-
# Teste em: https://openrouter.ai/keys
```

### Vectorstore Corrompido / Versão Incompatível
```bash
# Delete e reconstrua
rm -rf data/vectorstore
python src/chatbot.py --rebuild
```

### Streamlit Não Atualiza Categoria Nova
```bash
# Reinicia o servidor Streamlit (Ctrl+C + streamlit run src/app.py)
# CATEGORIAS_DOCS é carregada no import do módulo
```

---

## 📝 Padrões de Código

### Imports
```python
# Stdlib first
import os
from pathlib import Path

# Third-party
from langchain_...

# Local
from chatbot import ...
```

### Type Hints (Opcional mas Recomendado)
```python
def build_chain(vectorstore, llm_model: str = None, categoria_filtro: str = None) -> ChatChain:
    ...
```

### Docstrings (Estilo Google/NumPy)
```python
def load_documents():
    """Carrega todos os documentos da pasta /docs organizados por categoria.
    
    Returns:
        List[Document]: Documentos com metadata.categoria e metadata.categoria_nome
    """
```

### Config via `.env` (Nunca Hardcode)
```python
# Ruim
CHUNK_SIZE = 1000

# Bom
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "1000"))
```

---

## 🔧 Comandos Úteis

```bash
# Verificar dependências desatualizadas
pip list --outdated

# Reinstalar tudo limpo
rm -rf venv && python -m venv venv && source venv/bin/activate && pip install -r requirements.txt

# Ver tamanho do vectorstore
du -sh data/vectorstore/

# Contar chunks indexados
venv/bin/python -c "
from chatbot import load_vectorstore, get_embeddings
vs = load_vectorstore(get_embeddings())
print(f'Total vetores: {vs.index.ntotal}')
"

# Backup do vectorstore
tar -czf vectorstore_backup_$(date +%Y%m%d).tar.gz data/vectorstore/
```

---

## 📦 Deploy (Produção)

### Docker (Exemplo)
```dockerfile
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/
COPY docs/ ./docs/
COPY .env .env

EXPOSE 8501
CMD ["streamlit", "run", "src/app.py", "--server.port=8501", "--server.address=0.0.0.0"]
```

### Variáveis de Produção
```bash
# .env.production
OPENROUTER_API_KEY=sk-or-xxx
OPENROUTER_MODEL=meta-llama/llama-3.2-3b-instruct:free
OLLAMA_BASE_URL=http://host.docker.internal:11434  # Se Ollama no host
TEMPERATURE=0.2
TOP_K=5
```

---

## 🤝 Contribuindo

1. **Branch**: `feature/nome-da-feature` ou `fix/nome-do-bug`
2. **Commits**: Convencional (`feat:`, `fix:`, `docs:`, `refactor:`)
3. **PR**: Descreva o quê e por quê, teste local (`--rebuild` + web)
4. **Review**: Pelo menos 1 aprovação

---

## 📚 Referências Úteis

- [LangChain LCEL Docs](https://python.langchain.com/docs/expression_language/)
- [FAISS Index Types](https://github.com/facebookresearch/faiss/wiki/Guidelines-to-choose-an-index)
- [Streamlit Chat Elements](https://docs.streamlit.io/develop/api-reference/chat/st.chat_message)
- [Ollama API](https://github.com/ollama/ollama/blob/main/docs/api.md)
- [OpenRouter Models](https://openrouter.ai/models)

---

*Última atualização: 2026-08-30*