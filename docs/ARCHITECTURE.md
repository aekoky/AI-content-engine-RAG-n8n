# Architecture Guide

## Overview

The AI Workflow System follows a **distributed systems architecture** pattern where AI workflows are decomposed into four distinct layers with clear boundaries and responsibilities.

## Design Philosophy

> **Treat AI workflows as distributed systems, not scripts.**

Traditional approaches to AI automation often result in monolithic, fragile implementations. This architecture emphasizes:

1. **Separation of Concerns**: Each layer has a single, well-defined responsibility
2. **Modularity**: Components can be swapped without breaking the system
3. **Observability**: Every layer exposes metrics and logs
4. **Fault Tolerance**: Failures in one layer don't cascade
5. **Testability**: Components can be tested in isolation

## The Four-Layer Architecture

```mermaid
graph LR
    A[Orchestration Layer] --> B[Retrieval Layer]
    B --> C[Reasoning Layer]
    C --> D[Side Effects Layer]
    
    style A fill:#e1f5ff
    style B fill:#fff3e0
    style C fill:#f3e5f5
    style D fill:#e8f5e9
```

### Layer 1: Orchestration

**Responsibility**: Coordinate workflow execution, manage state, handle scheduling

**Technologies**: n8n, Temporal, Prefect, Apache Airflow

**Key Concerns**:
- Schedule management (cron, event-based triggers)
- State persistence (which repositories processed, published posts)
- Error recovery and retry logic
- Workflow versioning
- Execution monitoring

**Example n8n Pattern**:
```javascript
// Schedule Trigger → HTTP Request → Filter → State Check → Process
{
  "nodes": [
    {"type": "scheduleTrigger", "interval": "daily"},
    {"type": "httpRequest", "url": "https://api.github.com/user/repos"},
    {"type": "filter", "conditions": ["visibility === public"]},
    {"type": "dataTable", "operation": "get", "filter": "published === false"}
  ]
}
```

**State Management Pattern**:
- Use data tables or databases to track: processed items, timestamps, status flags
- Implement idempotency: same input produces same output
- Version workflows to enable rollbacks

### Layer 2: Retrieval

**Responsibility**: Gather relevant context from knowledge bases using semantic search

**Technologies**: 
- Vector Stores: Qdrant, Pinecone, Weaviate, In-Memory
- Embeddings: OpenAI, Google Gemini, Cohere, Local models
- Storage: PostgreSQL with pgvector, Redis

**Key Concerns**:
- **Chunking Strategy**: How to split documents (character, token, semantic)
- **Embedding Quality**: Model selection impacts retrieval accuracy
- **Vector Store Selection**: In-memory for dev, persistent for production
- **Top-K Selection**: Balance between context and noise
- **Metadata Filtering**: Pre-filter by file type, date, repository

**Chunking Strategies**:

| Strategy | Use Case | Pros | Cons |
|----------|----------|------|------|
| **Character-based** | General text | Fast, simple | May split sentences |
| **Token-based** | LLM context optimization | Precise token counts | Requires tokenizer |
| **Semantic** | High-quality retrieval | Preserves meaning | Slower, more complex |

**Implementation Example**:
```javascript
// GitHub file traversal → File filtering → Embedding → Vector store
{
  "nodes": [
    {"type": "github", "operation": "listFiles", "recursive": true},
    {"type": "code", "filter": "file.extension in ['.ts', '.py', '.md']"},
    {"type": "embeddingsOpenAI", "model": "text-embedding-3-small"},
    {"type": "vectorStore", "mode": "insert", "memoryKey": "repo_knowledge"}
  ]
}
```

**Performance Optimization**:
- Cache embeddings to reduce API calls
- Batch processing for large repositories
- Incremental updates (only embed changed files)

### Layer 3: Reasoning

**Responsibility**: Make decisions, generate content, orchestrate multi-step thinking

**Technologies**: 
- LLMs: GPT-4, Claude, Gemini, Groq (fast), Local models
- Frameworks: LangChain, LlamaIndex, AutoGPT patterns
- Tools: Vector store retrieval, web search, code execution

**Key Concerns**:
- **Prompt Engineering**: Clear instructions, examples, constraints
- **Tool Orchestration**: When to call which tools
- **Multi-Model Selection**: Use fast models for simple tasks, powerful for complex
- **Context Management**: Fit retrieved context within token limits
- **Output Validation**: Ensure generated content meets requirements

**Agent Pattern**:
```
User Query → Agent Planning → Tool Calls → Synthesis → Output Validation
```

**Example Agent Configuration**:
```javascript
{
  "type": "agent",
  "prompt": `You are analyzing GitHub source code.
  
  TOOLS AVAILABLE:
  - vector_store_key: Retrieve code snippets and documentation
  
  TASK:
  1. Identify ONE meaningful technical insight
  2. Generate a senior-level LinkedIn post
  3. Include repository link
  
  CONSTRAINTS:
  - No code blocks in output
  - 80-150 words
  - Professional tone
  - Specific, not generic`,
  "tools": ["vector_store_key"],
  "model": "gemini-pro",
  "temperature": 0.7
}
```

**Multi-Model Strategy**:

| Task Type | Model Choice | Reasoning |
|-----------|-------------|-----------|
| **Fast classification** | Groq Mixtral | 10x faster, lower cost |
| **Complex reasoning** | GPT-4, Claude Opus | Better accuracy |
| **Content generation** | Gemini Pro | Good balance |
| **Code analysis** | Claude | Strong code understanding |

### Layer 4: Side Effects

**Responsibility**: Execute external actions based on reasoning layer output

**Technologies**: API integrations, database writes, notifications

**Key Concerns**:
- **Idempotency**: Ensure operations can be retried safely
- **Transaction Management**: Rollback failed operations
- **Rate Limiting**: Respect API limits
- **Error Handling**: Graceful degradation
- **Monitoring**: Track success/failure rates

**Side Effect Patterns**:

1. **API Calls** (LinkedIn, Slack, Email)
   ```javascript
   {
     "type": "linkedIn",
     "operation": "createPost",
     "text": "{{ $json.output }}",
     "retries": 3,
     "backoff": "exponential"
   }
   ```

2. **State Updates**
   ```javascript
   {
     "type": "dataTable",
     "operation": "update",
     "filter": {"id": "{{ $json.id }}"},
     "data": {"published": true, "publishedAt": "{{ $now }}"}
   }
   ```

3. **Notifications**
   ```javascript
   {
     "type": "slack",
     "channel": "#automation-logs",
     "message": "Published post for repo {{ $json.repo }}"
   }
   ```

## Data Flow

```mermaid
sequenceDiagram
    participant O as Orchestration
    participant R as Retrieval
    participant A as Reasoning
    participant S as Side Effects
    
    O->>O: Schedule triggers
    O->>O: Fetch repositories
    O->>O: Check state (published?)
    O->>R: Request relevant code
    R->>R: Semantic search
    R-->>O: Return context
    O->>A: Generate content + context
    A->>R: Query vector store (tool)
    R-->>A: Return snippets
    A->>A: Synthesize insights
    A-->>O: Generated post
    O->>S: Publish to LinkedIn
    S-->>O: Success confirmation
    O->>O: Update state
```

## Error Handling Strategies

### 1. Retry with Exponential Backoff
```javascript
const retryConfig = {
  maxAttempts: 3,
  backoff: "exponential",
  initialDelay: 1000,
  maxDelay: 10000
};
```

### 2. Circuit Breaker Pattern
```javascript
if (failureRate > 50% in last 10 requests) {
  openCircuit();
  useAlternativeService();
}
```

### 3. Graceful Degradation
```javascript
try {
  post = await aiAgent.generate();
} catch (error) {
  post = fallbackTemplate.fill(data);
  notifyTeam(error);
}
```

## Scalability Considerations

### Horizontal Scaling
- **Orchestration**: Run multiple n8n instances with shared database
- **Retrieval**: Distributed vector stores (Qdrant cluster)
- **Reasoning**: Load balance across multiple LLM providers
- **Side Effects**: Queue-based processing (Redis, RabbitMQ)

### Vertical Optimization
- **Caching**: Redis for embeddings, API responses
- **Batch Processing**: Process multiple items in parallel
- **Async Operations**: Non-blocking I/O for API calls
- **Resource Limits**: Set memory/CPU constraints per workflow

## Security Architecture

### API Key Management
```javascript
// WRONG: Hardcoded keys
const apiKey = "sk-1234...";

// RIGHT: Environment variables + secrets manager
const apiKey = process.env.OPENAI_API_KEY; // Retrieved from n8n credentials
```

### Data Sanitization
```javascript
// Before sending to LLM
function sanitize(data) {
  // Remove PII, credentials, sensitive paths
  return data
    .replace(/\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b/g, '[EMAIL]')
    .replace(/sk-[a-zA-Z0-9]{20,}/g, '[API_KEY]');
}
```

### Rate Limiting
```javascript
const limiter = {
  openai: { requestsPerMinute: 50 },
  github: { requestsPerHour: 5000 },
  linkedin: { postsPerDay: 10 }
};
```

## Observability

### Logging Strategy
```javascript
// Structured logging at each layer
logger.info({
  layer: "reasoning",
  operation: "generate_post",
  repository: repo.name,
  model: "gemini-pro",
  tokensUsed: 1250,
  latency: 2300,
  success: true
});
```

### Metrics to Track
- **Orchestration**: Workflow execution time, failure rate
- **Retrieval**: Embedding generation time, vector search latency
- **Reasoning**: LLM API latency, token usage, cost per request
- **Side Effects**: API success rate, retry count

### Monitoring Dashboard
```javascript
// Example metrics
const metrics = {
  workflowsExecuted: 150,
  successRate: 0.96,
  avgExecutionTime: "45s",
  costPerRun: "$0.12",
  postsPublished: 144
};
```

## Testing Strategy

### Unit Tests
- Test individual components (filters, transformations)
- Mock external APIs

### Integration Tests
- Test layer interactions
- Use sample repositories with known outputs

### End-to-End Tests
- Run full workflow with test data
- Verify final output quality

## Adapting the Architecture

This architecture is **pattern-based**, not **technology-specific**. You can substitute:

| Component | Alternatives |
|-----------|-------------|
| n8n | Temporal, Prefect, Zapier, Make |
| In-Memory Vector Store | Qdrant, Pinecone, Weaviate |
| OpenAI Embeddings | Cohere, local models (sentence-transformers) |
| Gemini LLM | GPT-4, Claude, Llama 3, Mixtral |
| LinkedIn API | Slack, Twitter, Email, Notion |

The **principles remain the same**: clear separation, modularity, observability.

## Next Steps

- Read [RAG Implementation Guide](RAG_IMPLEMENTATION.md) for retrieval layer details
- Explore [Agent Patterns](AGENT_PATTERNS.md) for reasoning layer strategies
- Review [Production Readiness](PRODUCTION_READINESS.md) for deployment guidance
