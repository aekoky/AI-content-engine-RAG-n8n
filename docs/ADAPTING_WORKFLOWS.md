# Adapting Workflows to Your Use Cases

## Overview

This guide shows you how to adapt the AI Workflow System architecture to different use cases. The core pattern remains the same: **Orchestration → Retrieval → Reasoning → Side Effects**.

## The Adaptation Framework

### Step 1: Define Your Use Case

Answer these questions:

1. **What is the trigger?** (Schedule, event, manual, webhook)
2. **What data do you need?** (APIs, databases, files, user input)
3. **What knowledge is required?** (Documentation, code, historical data)
4. **What decision/content needs generation?** (Classification, summarization, creation)
5. **What action should be taken?** (API call, notification, database update)

### Step 2: Map to Architecture Layers

| Layer | Your Adaptation |
|-------|----------------|
| **Orchestration** | How will workflow be triggered and coordinated? |
| **Retrieval** | What knowledge base needs to be built? |
| **Reasoning** | What should the LLM agent do? |
| **Side Effects** | What external actions should happen? |

## Example Adaptations

### Use Case 1: Code Review Automation

#### Original: LinkedIn Content
```
Trigger: Daily schedule
Data: GitHub repositories
Knowledge: Code files
Decision: Generate LinkedIn post
Action: Publish to LinkedIn
```

#### Adapted: Code Review
```
Trigger: Pull request opened (webhook)
Data: PR diff, files changed
Knowledge: Codebase context, style guides
Decision: Generate code review comments
Action: Post comments on GitHub PR
```

#### Implementation Changes

**Orchestration Layer**:
```javascript
// OLD: Schedule trigger
{
  "type": "scheduleTrigger",
  "interval": "daily"
}

// NEW: Webhook trigger
{
  "type": "webhook",
  "path": "github-pr-hook",
  "authentication": "headerAuth"
}
```

**Retrieval Layer**:
```javascript
// OLD: All repository files
{
  "type": "github",
  "operation": "listFiles",
  "recursive": true
}

// NEW: Only changed files
{
  "type": "httpRequest",
  "url": "{{ $json.pull_request.url }}/files",
  "method": "GET"
}
```

**Reasoning Layer**:
```javascript
// OLD: Generate LinkedIn post
const prompt = `Generate a LinkedIn post about this code...`;

// NEW: Review code changes
const prompt = `You are a senior code reviewer.

CHANGED FILES:
{{ $json.files }}

TASK:
1. Identify potential bugs, security issues, or performance problems
2. Check for adherence to best practices
3. Suggest improvements

OUTPUT FORMAT:
For each issue:
- File: [filename]
- Line: [line number]
- Severity: [low/medium/high]
- Issue: [description]
- Suggestion: [recommendation]
`;
```

**Side Effects Layer**:
```javascript
// OLD: Post to LinkedIn
{
  "type": "linkedIn",
  "operation": "createPost"
}

// NEW: Comment on PR
{
  "type": "github",
  "operation": "createPullRequestReview",
  "owner": "{{ $json.repository.owner }}",
  "repo": "{{ $json.repository.name }}",
  "pullRequestNumber": "{{ $json.number }}",
  "comments": "{{ $json.reviewComments }}"
}
```

### Use Case 2: Internal Knowledge Base Automation

#### Scenario
Automatically maintain internal documentation by:
1. Monitoring Slack channels for technical discussions
2. Extracting valuable insights
3. Updating Notion knowledge base

#### Architecture Mapping

**Orchestration**: Slack webhook (new message posted)

**Retrieval**: 
- Recent channel history (context)
- Existing Notion pages (avoid duplicates)
- Company documentation (style guide)

**Reasoning**:
- Classify message importance
- Extract key information
- Format as documentation

**Side Effects**:
- Create/update Notion page
- Notify team in Slack thread

#### Implementation

```javascript
// 1. ORCHESTRATION
{
  "type": "webhook",
  "path": "slack-message",
  "filter": {
    "channel": "#engineering-discussions",
    "containsKeywords": ["architecture", "decision", "pattern"]
  }
}

// 2. RETRIEVAL - Build context
{
  "type": "slack",
  "operation": "getChannelHistory",
  "channelId": "{{ $json.channel }}",
  "limit": 20
}

// Embed recent messages
{
  "type": "embeddingsOpenAI",
  "input": "{{ $json.messages }}"
}

// Search existing documentation
{
  "type": "notion",
  "operation": "searchPages",
  "query": "{{ $json.message.text }}"
}

// 3. REASONING
{
  "type": "agent",
  "prompt": `You are maintaining a technical knowledge base.

SLACK MESSAGE:
{{ $json.message.text }}

CONTEXT (recent discussion):
{{ $json.channelHistory }}

EXISTING DOCS:
{{ $json.notionPages }}

TASK:
1. Determine if this is worth documenting
2. If yes, extract the key insight
3. Format as a documentation entry
4. Suggest title and category

OUTPUT: JSON
{
  "shouldDocument": boolean,
  "title": string,
  "category": string,
  "content": string,
  "relatedPages": [string]
}
`
}

// 4. SIDE EFFECTS
{
  "type": "notion",
  "operation": "createPage",
  "database": "Engineering Knowledge Base",
  "properties": {
    "Title": "{{ $json.title }}",
    "Category": "{{ $json.category }}",
    "Content": "{{ $json.content }}",
    "Source": "{{ $json.message.permalink }}"
  }
}

{
  "type": "slack",
  "operation": "replyToThread",
  "message": "📚 Documented: {{ $json.title }}"
}
```

### Use Case 3: Customer Support Automation

#### Scenario
Intelligently route and respond to customer support tickets.

#### Architecture

**Orchestration**: Email received / Ticket created

**Retrieval**:
- Company knowledge base
- Previous tickets from customer
- Product documentation

**Reasoning**:
- Classify urgency and category
- Generate draft response
- Suggest internal routing

**Side Effects**:
- Update ticket system
- Send response (if confidence high)
- Notify appropriate team

```javascript
// Workflow structure
{
  "nodes": [
    // Trigger
    {"type": "webhook", "name": "New Ticket"},
    
    // Retrieval
    {"type": "vectorStore", "name": "Search KB"},
    {"type": "httpRequest", "name": "Get Customer History"},
    
    // Reasoning
    {"type": "agent", "name": "Analyze Ticket"},
    
    // Conditional routing
    {"type": "if", "condition": "confidence > 0.9"},
    
    // High confidence: Auto-respond
    {"type": "email", "name": "Send Response"},
    
    // Low confidence: Route to human
    {"type": "slack", "name": "Notify Support Team"}
  ]
}
```

### Use Case 4: Content Generation Pipeline

#### Scenario
Generate blog posts from technical documentation.

**Source**: GitHub repository with markdown docs
**Output**: SEO-optimized blog posts

```javascript
// ORCHESTRATION
{
  "type": "scheduleTrigger",
  "interval": "weekly"
}

// RETRIEVAL
{
  "nodes": [
    {"type": "github", "operation": "listFiles", "filter": "*.md"},
    {"type": "github", "operation": "getFile"},
    {"type": "embeddingsGemini"},
    {"type": "vectorStore", "mode": "insert"}
  ]
}

// REASONING
{
  "type": "agent",
  "systemPrompt": `You are a technical content writer.

TASK: Transform technical documentation into blog posts

APPROACH:
1. Use vector_store to find related documentation
2. Identify a topic not recently covered
3. Generate SEO-friendly blog post

STYLE:
- Clear, accessible language
- Real code examples
- Practical takeaways

LENGTH: 1000-1500 words
`,
  "tools": ["vector_store"]
}

// SIDE EFFECTS
{
  "nodes": [
    {"type": "wordpress", "operation": "createDraft"},
    {"type": "slack", "message": "New blog draft ready for review"}
  ]
}
```

## Common Adaptation Patterns

### Pattern 1: Changing the Trigger

| Trigger Type | Use Cases | Implementation |
|--------------|-----------|----------------|
| **Schedule** | Periodic reports, daily digests | `scheduleTrigger` |
| **Webhook** | Real-time events (PR, new ticket) | `webhook` node |
| **Manual** | On-demand processing | `manualTrigger` |
| **File Upload** | Document processing | `webhook` + file upload |
| **Database Change** | Data pipeline triggers | Database trigger + webhook |

### Pattern 2: Swapping Data Sources

| Original | Replacement | Changes Needed |
|----------|-------------|----------------|
| GitHub | GitLab | API endpoints, authentication |
| LinkedIn | Twitter/X | Different API structure, character limits |
| In-Memory Vector Store | Qdrant | Connection config, persistence |
| OpenAI Embeddings | Gemini | Different model parameters |

### Pattern 3: Modifying Agent Behavior

```javascript
// Template for agent adaptation
const agentPromptTemplate = `
## ROLE
You are a [your role here]

## CONTEXT
- Input data: [describe data]
- Audience: [who will consume output]
- Goal: [what should be achieved]

## TOOLS AVAILABLE
- [tool_name]: [when to use it]

## TASK
[detailed instructions]

## CONSTRAINTS
- [what NOT to do]
- [format requirements]
- [length limits]

## OUTPUT FORMAT
[structure specification]

## EXAMPLE
[one concrete example]
`;
```

### Pattern 4: Adding Validation Layers

```javascript
// Insert between reasoning and side effects
{
  "type": "code",
  "name": "Validate Output",
  "code": `
    const output = $json.generatedContent;
    
    // Define validation rules
    const validations = {
      hasRequiredFields: output.title && output.content,
      meetsLengthReq: output.content.length >= 100,
      containsNoErrors: !output.toLowerCase().includes('error'),
      passesToxicityCheck: toxicityScore(output) < 0.3
    };
    
    if (!Object.values(validations).every(Boolean)) {
      throw new Error('Validation failed: ' + JSON.stringify(validations));
    }
    
    return $json;
  `
}
```

## Reusable Component Library

### Component: File Extension Filter

```javascript
// Reusable across any file-based workflow
function filterByExtension(files, allowedExtensions) {
  return files.filter(f => 
    allowedExtensions.some(ext => f.path.endsWith(ext))
  );
}

// Usage
const codeFiles = filterByExtension($input.all(), ['.js', '.ts', '.py']);
const docFiles = filterByExtension($input.all(), ['.md', '.txt']);
```

### Component: Cost Tracker

```javascript
// Track LLM costs across any workflow
class CostTracker {
  constructor() {
    this.totalCost = 0;
  }
  
  track(model, inputTokens, outputTokens) {
    const cost = calculateCost(model, inputTokens, outputTokens);
    this.totalCost += cost;
    
    console.log(`Current workflow cost: $${this.totalCost.toFixed(4)}`);
    return cost;
  }
}
```

### Component: Deduplication

```javascript
// Prevent processing the same item twice
{
  "type": "dataTable",
  "operation": "get",
  "filter": {
    "identifier": "{{ $json.id }}"
  }
}

{
  "type": "if",
  "condition": "{{ $json.isEmpty() }}"  // Only proceed if not found
}
```

## Checklist for Adaptation

- [ ] **Data Sources**: Identified all required data inputs
- [ ] **Knowledge Base**: Determined what to embed and retrieve
- [ ] **Agent Prompt**: Written clear instructions for LLM
- [ ] **Output Validation**: Defined quality checks
- [ ] **Error Handling**: Implemented retry and fallback logic
- [ ] **State Management**: Tracking processed items
- [ ] **Cost Estimation**: Calculated per-execution cost
- [ ] **Testing**: Created test cases with sample data
- [ ] **Monitoring**: Set up execution logging
- [ ] **Documentation**: Documented configuration and setup

## Step-by-Step Adaptation Process

### Stage 1: Design (2-4 hours)

1. **Map your workflow** on paper
2. **Identify data sources** and APIs needed
3. **Design agent prompts** with examples
4. **List validation criteria** for output
5. **Estimate costs** (API calls, LLM tokens)

### Stage 2: Prototype (1-2 days)

1. **Set up n8n** and required credentials
2. **Build orchestration layer** (trigger + data fetching)
3. **Implement retrieval** (simple version, no optimization)
4. **Create agent** with basic prompt
5. **Test with 1-2 examples** manually

### Stage 3: Refine (2-3 days)

1. **Optimize retrieval** (better chunking, metadata)
2. **Enhance prompts** based on test outputs
3. **Add error handling** and retries
4. **Implement validation** checks
5. **Add state management** to prevent duplicates

### Stage 4: Production (1 week)

1. **Set up monitoring** and alerts
2. **Configure backups**
3. **Load test** with realistic volume
4. **Document** setup and troubleshooting
5. **Deploy** and monitor closely

## Getting Help

### Community Resources

- **n8n Forum**: https://community.n8n.io
- **n8n Documentation**: https://docs.n8n.io
- **LangChain Docs**: https://python.langchain.com/docs

### Debugging Tips

1. **Use `Console.log`**: Add logging in Code nodes
2. **Test in isolation**: Run each node separately
3. **Check API responses**: View raw HTTP responses
4. **Simplify prompts**: Start simple, add complexity gradually
5. **Test with small data**: Don't process 1000 items on first run

## Next Steps

1. Choose a use case from your organization
2. Fill out the [adaptation framework](#step-1-define-your-use-case)
3. Find the most similar [example](#example-adaptations)
4. Follow the [step-by-step process](#step-by-step-adaptation-process)
5. Share your adapted workflow with the community!

## Contributing Your Adaptations

If you create an interesting adaptation:

1. Fork this repository
2. Add your workflow to `examples/community/`
3. Include a detailed README
4. Submit a pull request

See [CONTRIBUTING.md](../CONTRIBUTING.md) for guidelines.
