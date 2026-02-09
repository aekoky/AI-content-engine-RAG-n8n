# RAG Implementation Guide

## Overview

Retrieval-Augmented Generation (RAG) is the foundation of the retrieval layer in our architecture. This guide covers practical implementation strategies for building production-grade RAG systems.

## What is RAG?

RAG combines:
1. **Information Retrieval**: Finding relevant documents using semantic search
2. **Generation**: Using retrieved context to inform LLM responses

```mermaid
graph LR
    A[User Query] --> B[Embed Query]
    B --> C[Semantic Search]
    C --> D[Retrieve Top-K]
    D --> E[LLM + Context]
    E --> F[Generated Response]
```

## Embedding Strategies

### Model Selection

| Model | Dimension | Use Case | Cost | Performance |
|-------|-----------|----------|------|-------------|
| **text-embedding-3-small** | 1536 | General purpose | Low | Fast |
| **text-embedding-3-large** | 3072 | High accuracy | Medium | Slower |
| **models/embedding-001** (Gemini) | 768 | Google ecosystem | Low | Fast |
| **all-MiniLM-L6-v2** (Local) | 384 | Privacy-focused | Free | Very fast |

### Implementation in n8n

```javascript
// OpenAI Embeddings Node
{
  "type": "@n8n/n8n-nodes-langchain.embeddingsOpenAi",
  "credentials": "openAiApi",
  "parameters": {
    "model": "text-embedding-3-small",
    "stripNewLines": true,
    "batchSize": 512
  }
}

// Google Gemini Embeddings Node
{
  "type": "@n8n/n8n-nodes-langchain.embeddingsGoogleGemini",
  "credentials": "googlePalmApi",
  "parameters": {
    "modelName": "models/gemini-embedding-001"
  }
}
```

### Embedding Best Practices

1. **Normalize Text**: Remove extra whitespace, standardize formatting
2. **Batch Processing**: Embed multiple documents in single API call
3. **Cache Embeddings**: Store in database to avoid recomputation
4. **Version Embeddings**: Track which model version was used

```javascript
// Example: Preprocessing before embedding
function preprocessForEmbedding(text) {
  return text
    .replace(/\s+/g, ' ')           // Normalize whitespace
    .replace(/```[\s\S]*?```/g, '') // Remove code blocks if not needed
    .trim()
    .slice(0, 8000);                // Limit to model's max tokens
}
```

## Chunking Strategies

### Why Chunking Matters

- LLMs have token limits
- Smaller chunks = more precise retrieval
- Larger chunks = more context per match

### Strategy Comparison

#### 1. Character-Based Chunking
**Best for**: Quick implementation, general text

```javascript
{
  "type": "textSplitterRecursiveCharacterTextSplitter",
  "parameters": {
    "chunkSize": 1000,
    "chunkOverlap": 100
  }
}
```

**Pros**: Simple, fast
**Cons**: May split mid-sentence

#### 2. Token-Based Chunking
**Best for**: Precise LLM context management

```javascript
{
  "type": "textSplitterTokenTextSplitter",
  "parameters": {
    "chunkSize": 512,
    "chunkOverlap": 50,
    "encodingName": "cl100k_base" // GPT-4 tokenizer
  }
}
```

**Pros**: Exact token counts
**Cons**: Requires tokenizer, slower

#### 3. Semantic Chunking
**Best for**: High-quality retrieval

```javascript
// Pseudo-code (not built into n8n)
function semanticChunk(text) {
  const sentences = splitIntoSentences(text);
  const embeddings = embed(sentences);
  
  // Group sentences with similar embeddings
  return clusterBySimilarity(embeddings, threshold=0.8);
}
```

**Pros**: Preserves meaning
**Cons**: Computationally expensive

### Recommended Chunking Parameters

| Content Type | Chunk Size | Overlap | Strategy |
|--------------|------------|---------|----------|
| **Documentation** | 1000 chars | 100 | Character |
| **Code files** | 500 chars | 50 | Character |
| **Long articles** | 512 tokens | 50 | Token |
| **API responses** | 2000 chars | 200 | Character |

### Overlap Importance

```javascript
// Without overlap
Chunk 1: "The function processes data by..."
Chunk 2: "...transforming input into output."

// With overlap (100 characters)
Chunk 1: "The function processes data by transforming..."
Chunk 2: "...data by transforming input into output."
```

Overlap ensures context continuity across chunks.

## Vector Store Selection

### Development vs Production

| Environment | Recommendation | Why |
|-------------|---------------|-----|
| **Development** | In-Memory (n8n) | Fast setup, no infrastructure |
| **Staging** | Qdrant (Docker) | Persistent, production-like |
| **Production** | Qdrant Cloud / Pinecone | Scalable, managed, backups |

### In-Memory Vector Store (n8n)

```javascript
{
  "type": "@n8n/n8n-nodes-langchain.vectorStoreInMemory",
  "parameters": {
    "mode": "insert",
    "memoryKey": "code_knowledge"
  },
  "connections": {
    "embedding": "embeddingsOpenAI",
    "document": "documentLoader"
  }
}
```

**Pros**: Zero setup, fast for small datasets
**Cons**: Lost on restart, limited to single workflow

### Qdrant (Production)

```javascript
{
  "type": "@n8n/n8n-nodes-langchain.vectorStoreQdrant",
  "parameters": {
    "mode": "insert",
    "qdrantUrl": "https://your-cluster.qdrant.io",
    "collectionName": "github_repos",
    "apiKey": "{{ $credentials.qdrantApi }}"
  }
}
```

**Pros**: Open-source, self-hosted option, high performance
**Cons**: Requires infrastructure

### Pinecone (Managed)

```javascript
{
  "type": "@n8n/n8n-nodes-langchain.vectorStorePinecone",
  "parameters": {
    "mode": "insert",
    "pineconeIndex": "ai-workflows",
    "namespace": "repo-{{ $json.owner }}-{{ $json.name }}"
  }
}
```

**Pros**: Fully managed, scalable, automatic backups
**Cons**: Cost at scale

## Retrieval Strategies

### Top-K Selection

```javascript
{
  "name": "vector_store_tool",
  "description": "Retrieve relevant code snippets",
  "topK": 5  // Return top 5 most similar chunks
}
```

**Guidelines**:
- Start with `topK: 5`
- Increase for broader context (10-20)
- Decrease for focused, precise retrieval (2-3)

### Metadata Filtering

```javascript
// Store metadata with chunks
{
  "text": "function authenticate(user) {...}",
  "metadata": {
    "filePath": "src/auth/authenticate.ts",
    "fileType": "typescript",
    "repository": "CleanArchitecture",
    "timestamp": "2024-01-15"
  }
}

// Filter during retrieval
{
  "topK": 10,
  "filter": {
    "fileType": {"$eq": "typescript"},
    "repository": {"$eq": "CleanArchitecture"}
  }
}
```

### Hybrid Search (Advanced)

Combine semantic search with keyword search:

```javascript
// Pseudo-code
results = merge(
  semanticSearch(query, topK=10),
  keywordSearch(query, topK=10),
  weights=[0.7, 0.3]  // 70% semantic, 30% keyword
);
```

## GitHub Repository Ingestion Pattern

### Full Implementation

```javascript
// Step 1: List all files recursively
{
  "type": "github",
  "operation": "listFiles",
  "owner": "{{ $json.owner }}",
  "repository": "{{ $json.name }}",
  "filePath": "/",
  "recursive": true
}

// Step 2: Filter by file extension
{
  "type": "code",
  "code": `
    const allowedExtensions = ['.ts', '.js', '.py', '.md', '.java', '.cs'];
    return $input.all().filter(file => 
      allowedExtensions.some(ext => file.json.path.endsWith(ext))
    );
  `
}

// Step 3: Fetch file contents
{
  "type": "github",
  "operation": "getFile",
  "owner": "{{ $json.owner }}",
  "repository": "{{ $json.name }}",
  "filePath": "{{ $json.path }}"
}

// Step 4: Embed and store
{
  "type": "vectorStore",
  "mode": "insert",
  "memoryKey": "repo_{{ $json.name }}"
}
```

### Optimization: Incremental Updates

```javascript
// Only process changed files
SELECT * FROM embeddings 
WHERE repository = 'CleanArchitecture'
  AND file_hash != current_hash
  OR file_path NOT IN (SELECT file_path FROM embeddings);
```

## RAG Query Patterns

### Basic Pattern

```javascript
User: "How does authentication work?"
↓
System: Embed query → Search vector store → Return top 5 chunks
↓
LLM: Generate answer using chunks as context
```

### Advanced: Multi-Query Pattern

```javascript
// Generate multiple search queries for better coverage
const queries = await llm.generate(`
  Given user question: "${userQuestion}"
  Generate 3 different search queries that would find relevant information.
`);

// Search with each query
const results = await Promise.all(
  queries.map(q => vectorStore.search(q, topK=3))
);

// Deduplicate and rank
const topResults = deduplicate(results).slice(0, 10);
```

### Reranking Pattern

```javascript
// 1. Retrieve broad set of candidates (topK=20)
const candidates = await vectorStore.search(query, 20);

// 2. Rerank using cross-encoder
const reranked = await reranker.rank(query, candidates);

// 3. Return top 5 after reranking
return reranked.slice(0, 5);
```

## Cost Optimization

### Embedding Costs

| Model | Cost per 1M tokens | 1000 files (avg 500 tokens) |
|-------|-------------------|---------------------------|
| text-embedding-3-small | $0.02 | $0.01 |
| text-embedding-3-large | $0.13 | $0.065 |
| Gemini embedding | Free (rate limited) | $0 |

### Strategies to Reduce Costs

1. **Cache Embeddings**
   ```sql
   CREATE TABLE embeddings (
     file_path VARCHAR(255),
     file_hash VARCHAR(64),
     embedding VECTOR(1536),
     PRIMARY KEY (file_path, file_hash)
   );
   ```

2. **Batch Processing**
   ```javascript
   // Bad: Embed one file at a time (100 API calls)
   for (const file of files) {
     await embed(file);
   }
   
   // Good: Batch embed (5 API calls)
   const batches = chunk(files, 20);
   for (const batch of batches) {
     await embedBatch(batch);
   }
   ```

3. **Differential Updates**
   ```javascript
   // Only re-embed changed files
   const changedFiles = files.filter(f => 
     f.hash !== previousHash[f.path]
   );
   ```

## Quality Evaluation

### Metrics to Track

1. **Retrieval Precision**: % of retrieved chunks that are relevant
2. **Retrieval Recall**: % of relevant chunks that were retrieved
3. **Answer Accuracy**: Manual evaluation of final outputs

### Testing Retrieval Quality

```javascript
// Create test cases
const testCases = [
  {
    query: "How is authentication implemented?",
    expectedFiles: ["src/auth/authenticate.ts", "docs/auth.md"]
  },
  {
    query: "Database connection configuration",
    expectedFiles: ["config/database.ts", "README.md"]
  }
];

// Evaluate
for (const test of testCases) {
  const results = await vectorStore.search(test.query, 5);
  const retrievedFiles = results.map(r => r.metadata.filePath);
  
  const precision = intersection(retrievedFiles, test.expectedFiles).length 
                    / retrievedFiles.length;
  
  console.log(`Query: ${test.query}, Precision: ${precision}`);
}
```

## Common Pitfalls

### 1. Chunks Too Large
**Problem**: Noisy retrieval, irrelevant context
**Solution**: Reduce chunk size to 500-1000 characters

### 2. No Overlap
**Problem**: Missing context at chunk boundaries
**Solution**: Use 10-20% overlap

### 3. Wrong Embedding Model
**Problem**: Poor retrieval accuracy
**Solution**: Test multiple models on your data

### 4. Ignoring Metadata
**Problem**: Can't filter by file type, date, etc.
**Solution**: Always store metadata with chunks

### 5. Not Caching
**Problem**: Expensive re-embedding on every run
**Solution**: Implement caching layer

## Next Steps

- Implement the [GitHub ingestion pattern](../examples/linkedin-automation/) in your workflow
- Experiment with different chunking strategies on your data
- Set up [production vector store](PRODUCTION_READINESS.md#vector-stores) when scaling
- Learn [agent patterns](AGENT_PATTERNS.md) for using retrieved context
