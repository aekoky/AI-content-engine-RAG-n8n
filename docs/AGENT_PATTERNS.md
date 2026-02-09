# Agent Patterns Guide

## Overview

The reasoning layer uses **AI agents** to make decisions, generate content, and orchestrate complex multi-step workflows. This guide covers practical agent design patterns for production systems.

## What is an AI Agent?

An AI agent is an LLM that can:
1. **Plan**: Break down tasks into steps
2. **Use Tools**: Call functions to gather information or take actions
3. **Reason**: Make decisions based on context
4. **Generate**: Create structured or unstructured output

```mermaid
graph TD
    A[User Request] --> B{Agent Planning}
    B --> C[Tool: Vector Search]
    B --> D[Tool: API Call]
    B --> E[Tool: Code Execution]
    C --> F[Synthesis]
    D --> F
    E --> F
    F --> G[Validated Output]
```

## Agent Architectures

### 1. ReAct (Reasoning + Acting)

**Pattern**: Think → Act → Observe → Repeat

```javascript
{
  "type": "@n8n/n8n-nodes-langchain.agent",
  "parameters": {
    "promptType": "define",
    "text": `You are a technical content analyst.

TASK: Analyze GitHub repository and generate insights.

APPROACH:
1. **Think**: What information do I need?
2. **Act**: Use vector_store_key to retrieve relevant code
3. **Observe**: Review retrieved information
4. **Decide**: Is this sufficient? If not, search again
5. **Generate**: Create LinkedIn post

TOOLS AVAILABLE:
- vector_store_key: Search repository contents

OUTPUT FORMAT: Professional LinkedIn post (80-150 words)`
  },
  "tools": ["vector_store_key"],
  "model": "gemini-pro"
}
```

**When to use**: Multi-step tasks requiring iterative information gathering

### 2. Chain-of-Thought (CoT)

**Pattern**: Break down reasoning into explicit steps

```javascript
const cotPrompt = `
Analyze this code and explain its purpose.

STEP 1: Identify the main function or class
STEP 2: Determine inputs and outputs
STEP 3: Analyze the algorithm or pattern used
STEP 4: Assess code quality (readability, maintainability)
STEP 5: Extract one key insight

CODE:
{{ $json.code }}

Work through each step systematically.
`;
```

**When to use**: Complex reasoning tasks, educational content, debugging

### 3. Tool-Augmented Generation

**Pattern**: LLM decides when to call external tools

```javascript
{
  "type": "agent",
  "tools": [
    {
      "name": "search_repository",
      "description": "Search for specific code patterns or documentation",
      "parameters": {"query": "string"}
    },
    {
      "name": "get_file_structure",
      "description": "Get directory tree of repository",
      "parameters": {"path": "string"}
    },
    {
      "name": "analyze_dependencies",
      "description": "Extract dependencies from package.json or requirements.txt",
      "parameters": {"file": "string"}
    }
  ]
}
```

**When to use**: Agents need access to multiple data sources or actions

## Prompt Engineering for Agents

### Anatomy of a Production Prompt

```javascript
const agentPrompt = `
## ROLE
You are a senior software engineer analyzing codebases for technical insights.

## CONTEXT
- Repository: {{ $json.owner }}/{{ $json.name }}
- Language: {{ $json.language }}
- Purpose: Generate LinkedIn content for technical professionals

## TASK
Identify ONE specific, concrete technical pattern or insight from this repository.

## CONSTRAINTS
- No generic statements (e.g., "uses good practices")
- No code blocks in output
- No invented metrics or data
- Must reference actual implementation details

## PROCESS
1. Use vector_store_key to search for architectural patterns
2. Examine 3-5 different files for context
3. Identify a specific technique (e.g., "mediator pattern for domain events")
4. Formulate insight as learning/takeaway

## OUTPUT FORMAT
Write a LinkedIn post:
- Opening: State the insight directly
- Explanation: How it's implemented (50 words)
- Impact: Why it matters in production (30 words)
- Repository link: https://github.com/{{ $json.owner }}/{{ $json.name }}
- Hashtags: 4-6 relevant tags

LENGTH: 80-150 words total

## EXAMPLE
"Just explored a clean architecture implementation using the mediator pattern for domain events. The abstraction ensures business logic stays pure while infrastructure concerns are handled separately through event handlers. Key takeaway: strategic separation of concerns reduces bug density in complex systems.

Check it out: https://github.com/user/repo

#SoftwareArchitecture #CleanCode #DomainDrivenDesign"
`;
```

### Prompt Engineering Best Practices

| Principle | Example |
|-----------|---------|
| **Be Specific** | ❌ "Analyze the code" <br> ✅ "Identify the authentication mechanism used" |
| **Provide Examples** | Include 1-2 examples of desired output |
| **Set Constraints** | Explicitly state what NOT to do |
| **Define Format** | Specify structure, length, style |
| **Give Context** | Explain who the audience is and why this matters |

## Multi-Model Orchestration

### Strategy: Route by Task Complexity

```javascript
// Fast model for simple classification
const simpleTask = {
  model: "groq/mixtral-8x7b",  // 10x faster
  task: "Is this repository primarily frontend or backend?",
  maxTokens: 10
};

// Powerful model for complex reasoning
const complexTask = {
  model: "gemini-pro",
  task: "Analyze architectural patterns and generate insights",
  maxTokens: 500
};
```

### Strategy: Parallel Processing

```javascript
// Run multiple models simultaneously, compare outputs
const results = await Promise.all([
  gemini.generate(prompt),
  claude.generate(prompt),
  gpt4.generate(prompt)
]);

// Select best result based on criteria
const best = selectByQuality(results, {
  minLength: 80,
  maxLength: 150,
  hasHashtags: true,
  hasLink: true
});
```

### Model Selection Matrix

| Task Type | Model | Reasoning |
|-----------|-------|-----------|
| **Quick classification** | Groq Mixtral | 300 tokens/sec, $0.27/1M tokens |
| **Code understanding** | Claude Sonnet | Strong code analysis, handles large contexts |
| **Creative content** | GPT-4 | Versatile, good at matching tone |
| **Balanced reasoning** | Gemini Pro | Free tier available, good performance |
| **Cost-sensitive** | Groq / Gemini | Both offer generous free tiers |

## Tool Design Patterns

### Pattern 1: Vector Store Retrieval Tool

```javascript
{
  "name": "search_codebase",
  "type": "vectorStoreTool",
  "description": `Search the repository for code, documentation, or configuration files.

USE THIS TOOL WHEN:
- Looking for specific functionality implementation
- Finding documentation on a topic
- Understanding project structure

INPUT: Natural language query describing what you're looking for
OUTPUT: Relevant code snippets with file paths`,
  
  "parameters": {
    "topK": 5,
    "includeMetadata": true
  }
}
```

**Design principles**:
- Clear description of when to use the tool
- Specify input/output format
- Configure appropriate `topK` for task

### Pattern 2: API Integration Tool

```javascript
{
  "name": "get_pull_requests",
  "description": "Fetch recent pull requests for the repository",
  "function": async (repo) => {
    const response = await fetch(
      `https://api.github.com/repos/${repo}/pulls?state=all&per_page=10`
    );
    return response.json();
  }
}
```

### Pattern 3: Code Execution Tool

```javascript
{
  "name": "extract_dependencies",
  "description": "Parse package.json or requirements.txt to list dependencies",
  "function": (fileContent) => {
    const pkg = JSON.parse(fileContent);
    return {
      dependencies: Object.keys(pkg.dependencies || {}),
      devDependencies: Object.keys(pkg.devDependencies || {})
    };
  }
}
```

## Error Handling in Agents

### Pattern 1: Graceful Degradation

```javascript
const prompt = `
If you cannot find sufficient information in the repository:
1. State explicitly what information is missing
2. Generate content based on available information only
3. Do NOT invent details

Example fallback:
"Interesting ${language} project focused on ${topic}. While the implementation details require deeper analysis, the project structure suggests ${observation}."
`;
```

### Pattern 2: Retry with Context

```javascript
try {
  const result = await agent.run(query);
  
  if (!validateOutput(result)) {
    // Retry with more specific instructions
    const clarifiedQuery = `${query}

Previous output was invalid because: ${validationError}

Please ensure your output:
- Is 80-150 words
- Includes a repository link
- Contains 4-6 hashtags`;
    
    result = await agent.run(clarifiedQuery);
  }
  
  return result;
} catch (error) {
  return fallbackTemplate(repository);
}
```

### Pattern 3: Output Validation

```javascript
function validateLinkedInPost(post) {
  const checks = {
    hasLink: /github\.com/.test(post),
    hasHashtags: (post.match(/#\w+/g) || []).length >= 4,
    wordCount: post.split(' ').length >= 80 && post.split(' ').length <= 150,
    noCodeBlocks: !post.includes('```')
  };
  
  const passed = Object.values(checks).every(Boolean);
  
  if (!passed) {
    console.error('Validation failed:', checks);
    throw new Error('Invalid post format');
  }
  
  return true;
}
```

## Memory Management

### Short-Term Memory (within workflow)

```javascript
{
  "type": "memoryBufferWindow",
  "parameters": {
    "sessionIdType": "customKey",
    "sessionKey": "repo_{{ $json.name }}",
    "contextWindowLength": 5  // Remember last 5 interactions
  }
}
```

**Use case**: Multi-turn conversations, iterative refinement

### Long-Term Memory (across workflows)

```javascript
// Store generated insights in database
{
  "type": "dataTable",
  "operation": "insert",
  "data": {
    "repository": "{{ $json.name }}",
    "insight": "{{ $json.generatedPost }}",
    "timestamp": "{{ $now }}",
    "tags": "{{ $json.extractedTopics }}"
  }
}

// Retrieve similar past insights to avoid duplication
{
  "type": "dataTable",
  "operation": "get",
  "filter": {
    "repository": "{{ $json.name }}",
    "published": true
  },
  "limit": 10
}
```

## Advanced Patterns

### Self-Reflection Agent

```javascript
// Step 1: Generate initial content
const draft = await agent.generate(prompt);

// Step 2: Agent critiques its own work
const critique = await agent.generate(`
Review this LinkedIn post for quality:

${draft}

CRITERIA:
- Is the insight specific and actionable?
- Is the tone professional?
- Does it avoid generic statements?
- Is the length appropriate?

Provide constructive feedback.
`);

// Step 3: Agent revises based on critique
const final = await agent.generate(`
Original post:
${draft}

Feedback:
${critique}

Revise the post to address the feedback.
`);
```

### Multi-Agent Collaboration

```javascript
// Agent 1: Research
const insights = await researchAgent.run({
  task: "Extract 5 technical insights from the repository",
  tools: ["vector_store"]
});

// Agent 2: Writing
const drafts = await writerAgent.run({
  task: "Convert these insights into 5 LinkedIn post options",
  context: insights
});

// Agent 3: Selection
const best = await editorAgent.run({
  task: "Select the best post based on engagement potential",
  options: drafts
});
```

### Agentic Workflow (AutoGPT-style)

```javascript
const agenticPrompt = `
You are an autonomous agent. Your goal: Analyze a GitHub repository and publish a LinkedIn post.

YOU CAN:
1. Search the codebase (vector_store_key tool)
2. Request file contents
3. Formulate insights
4. Generate posts

WORKFLOW:
1. Plan your approach (which files/topics to investigate)
2. Execute your plan using available tools
3. Synthesize findings
4. Generate final output
5. Self-validate before returning

You have autonomy to decide:
- Which parts of the codebase to examine
- How many tool calls to make
- What angle to take for the post

CONSTRAINT: Maximum 10 tool calls to stay within budget.
`;
```

## Cost and Performance Optimization

### Caching Strategies

```javascript
// Cache expensive operations
const cache = new Map();

async function getCachedEmbedding(text) {
  const hash = hashText(text);
  
  if (cache.has(hash)) {
    return cache.get(hash);
  }
  
  const embedding = await embed(text);
  cache.set(hash, embedding);
  return embedding;
}
```

### Batching Tool Calls

```javascript
// Instead of 10 separate tool calls
const results = [];
for (const query of queries) {
  results.push(await vectorStore.search(query));
}

// Batch into single call
const results = await vectorStore.searchBatch(queries);
```

### Model Cost Comparison

| Model | Input Cost (per 1M tokens) | Output Cost (per 1M tokens) | Typical Usage Cost |
|-------|---------------------------|----------------------------|-------------------|
| Groq Mixtral | $0.27 | $0.27 | $0.005/request |
| Gemini Pro | Free tier | Free tier | $0/request* |
| GPT-4 Turbo | $10 | $30 | $0.15/request |
| Claude Sonnet | $3 | $15 | $0.05/request |

*Up to rate limits

## Testing Agent Behavior

### Unit Tests for Agents

```javascript
describe('LinkedIn Content Agent', () => {
  test('generates post within word limit', async () => {
    const result = await agent.run({ repository: 'test/repo' });
    const wordCount = result.split(' ').length;
    
    expect(wordCount).toBeGreaterThanOrEqual(80);
    expect(wordCount).toBeLessThanOrEqual(150);
  });
  
  test('includes repository link', async () => {
    const result = await agent.run({ repository: 'user/repo' });
    
    expect(result).toContain('github.com/user/repo');
  });
  
  test('does not include code blocks', async () => {
    const result = await agent.run({ repository: 'test/repo' });
    
    expect(result).not.toContain('```');
  });
});
```

### Integration Tests

```javascript
test('full workflow with real repository', async () => {
  const result = await runWorkflow({
    repository: 'CleanArchitecture',
    owner: 'testuser'
  });
  
  expect(result.success).toBe(true);
  expect(result.post).toBeDefined();
  expect(result.published).toBe(true);
});
```

## Common Pitfalls

### 1. Overly Broad Prompts
**Problem**: Agent generates generic, vague content
**Solution**: Add specific constraints, examples, and success criteria

### 2. No Output Validation
**Problem**: Invalid formats reach production
**Solution**: Implement validation before side effects

### 3. Infinite Tool Loops
**Problem**: Agent keeps calling tools without progress
**Solution**: Set maximum tool call limits

### 4. Ignoring Cost
**Problem**: Expensive models for simple tasks
**Solution**: Route tasks to appropriate model tier

### 5. Poor Tool Descriptions
**Problem**: Agent misuses or ignores tools
**Solution**: Write clear, detailed tool descriptions with usage examples

## Next Steps

- Implement a [basic agent](../examples/linkedin-automation/AI content engine RAG + n8n.json) in your workflow
- Experiment with different prompting strategies
- Set up [monitoring](PRODUCTION_READINESS.md#monitoring) for agent performance
- Learn about [production deployment](PRODUCTION_READINESS.md)
