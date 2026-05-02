import os
import uuid
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from langchain_community.document_loaders import DirectoryLoader, PyPDFLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_classic.chains import RetrievalQA
from langchain_core.prompts import ChatPromptTemplate
from dotenv import load_dotenv

load_dotenv()

router = APIRouter()

# Initialize global variable for vector store
vector_store = None
ACTIVE_INDEX_FILE = os.path.join("chroma_db", "ACTIVE_INDEX.txt")
OUT_OF_SCOPE_MESSAGE = "I cannot answer this based on the provided documents."

def get_llm():
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise Exception("OPENAI_API_KEY is not set properly in .env")
    return ChatOpenAI(model="gpt-4o-mini", openai_api_key=api_key)

def get_embeddings():
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise Exception("OPENAI_API_KEY is not set properly in .env")
    return OpenAIEmbeddings(model="text-embedding-3-small", openai_api_key=api_key)

def _write_active_index(persist_directory: str) -> None:
    os.makedirs("chroma_db", exist_ok=True)
    with open(ACTIVE_INDEX_FILE, "w", encoding="utf-8") as f:
        f.write(persist_directory)


def _read_active_index() -> str | None:
    if not os.path.exists(ACTIVE_INDEX_FILE):
        return None
    try:
        with open(ACTIVE_INDEX_FILE, "r", encoding="utf-8") as f:
            value = f.read().strip()
            return value or None
    except Exception:
        return None


def build_index(directory_path: str, persist_directory: str | None = None):
    global vector_store
    
    # Load documents
    txt_loader = DirectoryLoader(directory_path, glob="**/*.txt", loader_cls=TextLoader)
    md_loader = DirectoryLoader(directory_path, glob="**/*.md", loader_cls=TextLoader)
    pdf_loader = DirectoryLoader(directory_path, glob="**/*.pdf", loader_cls=PyPDFLoader)
    
    docs = txt_loader.load() + md_loader.load() + pdf_loader.load()
    
    if not docs:
        print("No documents found to index.")
        return
        
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    splits = text_splitter.split_documents(docs)
    
    # Use a unique persist directory per indexing run to avoid Windows file locks.
    persist_directory = persist_directory or os.path.join("chroma_db", f"index_{uuid.uuid4().hex}")
    vector_store = Chroma.from_documents(
        documents=splits,
        embedding=get_embeddings(),
        persist_directory=persist_directory,
    )
    _write_active_index(persist_directory)

class ChatRequest(BaseModel):
    query: str

@router.post("")
def chat(req: ChatRequest):
    global vector_store
    
    if vector_store is None:
        # Try to load existing
        active_dir = _read_active_index()
        if active_dir and os.path.exists(active_dir):
            vector_store = Chroma(persist_directory=active_dir, embedding_function=get_embeddings())
        else:
            raise HTTPException(status_code=400, detail="Index not built yet. Please select a folder and index first.")
            
    try:
        llm = get_llm()
        retriever = vector_store.as_retriever(search_kwargs={"k": 4})

        # Some Chroma/LangChain versions may not support relevance scoring.
        try:
            relevance_hits = vector_store.similarity_search_with_relevance_scores(req.query, k=4)
            if not relevance_hits:
                return {"answer": OUT_OF_SCOPE_MESSAGE, "citations": []}

            # Low-relevance retrieval is treated as out-of-scope to enforce guardrails.
            max_score = max(score for _, score in relevance_hits)
            if max_score < 0.2:
                return {"answer": OUT_OF_SCOPE_MESSAGE, "citations": []}
        except Exception:
            fallback_docs = vector_store.similarity_search(req.query, k=2)
            if not fallback_docs:
                return {"answer": OUT_OF_SCOPE_MESSAGE, "citations": []}
        
        # Guardrails system prompt
        system_prompt = (
            "You are an AI assistant specialized in answering questions strictly based on the provided documents. "
            "Use the following pieces of retrieved context to answer the question. "
            "If the answer is not contained within the context, say 'I cannot answer this based on the provided documents.' exactly. "
            "Do not hallucinate or use external knowledge. "
            "\n\n"
            "{context}"
        )
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            ("human", "{question}"),
        ])
        
        chain = RetrievalQA.from_chain_type(
            llm=llm,
            retriever=retriever,
            chain_type="stuff",
            chain_type_kwargs={"prompt": prompt},
            return_source_documents=True,
        )
        
        response = chain({"query": req.query})
        
        # Extract citations
        citations = []
        for doc in response.get("source_documents", []):
            source = doc.metadata.get("source", "Unknown")
            source = os.path.basename(source)
            if source not in citations:
                citations.append(source)
                
        answer = response.get("result") or response.get("output_text") or response.get("answer")
        return {
            "answer": answer,
            "citations": citations
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
