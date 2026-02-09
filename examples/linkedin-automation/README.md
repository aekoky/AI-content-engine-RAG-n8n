# LinkedIn Technical Content Automation

A production-ready n8n workflow that automatically generates and publishes technical LinkedIn posts from your GitHub repositories using RAG (Retrieval-Augmented Generation).

## Overview

This workflow demonstrates a complete AI automation system that:

1. **Ingests** GitHub repositories
2. **Builds** semantic knowledge base using RAG
3. **Extracts** concrete technical insights
4. **Generates** senior-level LinkedIn posts
5. **Publishes** automatically to LinkedIn

## Architecture

```
Schedule Trigger → Fetch Repos → Filter → Sync State →
  ↓
Build RAG Knowledge Base (Vector Store) ←
  ↓
AI Agent (Gemini + Vector Store Tool) →
  ↓
Publish to LinkedIn → Update State
```

## Prerequisites

### Required Accounts

- [x] **n8n** (self-hosted or cloud)
- [x] **GitHub** account with OAuth app
- [x] **LinkedIn** account with API access
- [x] **Google AI (Gemini)** API key (free tier available)
- [x] **Groq** API key (optional, for faster tool calls)
- [x] **OpenAI** API key (for embeddings)

### Required n8n Nodes

All LangChain nodes are included in n8n by default:
- `@n8n/n8n-nodes-langchain.agent`
- `@n8n/n8n-nodes-langchain.vectorStoreInMemory`
- `@n8n/n8n-nodes-langchain.toolVectorStore`
- `@n8n/n8n-nodes-langchain.embeddingsOpenAi`
- `@n8n/n8n-nodes-langchain.embeddingsGoogleGemini`

## Setup Guide

### Step 1: Import Workflow

1. Open n8n
2. Go to **Workflows** → **Import from File**
3. Select `AI content engine RAG + n8n.json` from this directory
4. Click **Import**

### Step 2: Configure Credentials

#### GitHub OAuth2
1. Create GitHub OAuth App: https://github.com/settings/developers
2. Set callback URL: `https://your-n8n-domain.com/rest/oauth2-credential/callback`
3. In n8n: **Settings** → **Credentials** → **Add Credential** → **GitHub OAuth2 API**
4. Enter Client ID and Client Secret

#### LinkedIn OAuth2
1. Create LinkedIn App: https://www.linkedin.com/developers/apps
2. Add redirect URL: `https://your-n8n-domain.com/rest/oauth2-credential/callback`
3. Request necessary permissions: `w_member_social`
4. In n8n: Add **LinkedIn OAuth2 API** credential

#### OpenAI API
1. Get API key: https://platform.openai.com/api-keys
2. In n8n: Add **OpenAI** credential

#### Google Gemini API
1. Get API key: https://makersuite.google.com/app/apikey
2. In n8n: Add **Google PaLM API** credential

#### Groq API (Optional)
1. Get API key: https://console.groq.com/keys
2. In n8n: Add **Groq API** credential

### Step 3: Create Data Table

The workflow uses n8n Data Tables for state management.

1. Go to **Data** → **Data Tables**
2. Create a new table named `Repos`
3. Add the following columns:

| Column Name | Type | Required |
|-------------|------|----------|
| name | String | Yes |
| owner | String | Yes |
| description | String | No |
| created_at | DateTime | No |
| updated_at | DateTime | No |
| stargazers_count | Number | No |
| watchers | Number | No |
| visibility | String | No |
| published | Boolean | Yes |

### Step 4: Configure Repository Filter

The workflow includes a `Filter` node that specifies which repositories to process.

**Edit the Filter node** to match your repositories:

```javascript
{
  "conditions": [
    {"leftValue": "={{ $json.name }}", "rightValue": "your-repo-name", "operator": "equals"},
    // Add more repositories...
  ],
  "combinator": "or"
}
```

### Step 5: Customize File Extensions

The `Code in JavaScript1` node filters files by extension.

**Edit to match your stack**:

```javascript
const extensions = [
  '.ts', '.js', '.py', '.java', '.cs', '.go',  // Add your languages
  '.md', '.json', '.yaml'                       // Documentation
];
```

### Step 6: Test the Workflow

#### Test 1: Sync Repository Data

1. Click **"Sync Data"** trigger
2. This will:
   - Fetch all repositories from GitHub
   - Filter by your criteria
   - Store in Data Table
   - Build RAG knowledge base

#### Test 2: Generate Post (without publishing)

1. Temporarily disable the **"Create a post"** LinkedIn node
2. Click **"Schedule Trigger"** → **"Execute Workflow"**
3. Review the generated post in execution output

#### Test 3: Full Execution

1. Re-enable the **"Create a post"** node
2. Click **"Schedule Trigger"** → **"Execute Workflow"**
3. Check LinkedIn for published post

### Step 7: Activate Schedule

1. Open **Schedule Trigger** node
2. Configure desired schedule (default: daily at 11 AM)
3. Click **Active** toggle to enable workflow

## Configuration Options

### Adjust Posting Frequency

Edit **Schedule Trigger** node:

```javascript
// Daily at 11 AM
{
  "rule": {
    "interval": [{"triggerAtHour": 11}]
  }
}

// Every Monday and Thursday at 9 AM
{
  "rule": {
    "interval": [
      {"triggerAtHour": 9, "triggerAtDay": 1},
      {"triggerAtHour": 9, "triggerAtDay": 4}
    ]
  }
}
```

### Customize Agent Prompt

Edit **AI Agent** node to change content style:

```javascript
// More technical detail
"Provide in-depth technical explanation with code patterns..."

// More business-focused
"Explain how this technical decision impacts product delivery..."

// Shorter posts
"Length: 60-100 words"
```

### Change LLM Models

**For Content Generation** (AI Agent):
- Default: Google Gemini Pro (free tier)
- Alternative: GPT-4 Turbo (higher quality, paid)
- Fast option: Groq Mixtral (very fast, low cost)

**For Vector Search** (Vector Store Tool):
- Default: Groq Mixtral (fast retrieval)
- Alternative: Same as agent model for consistency

### Adjust Retrieval Settings

Edit **Vector Store Tool** node:

```javascript
{
  "topK": 5,  // Number of code snippets to retrieve (3-10)
  "description": "..." // Customize retrieval instructions
}
```

## Monitoring & Debugging

### View Execution History

1. Go to **Executions** tab
2. Filter by workflow name
3. Click on execution to see node-by-node output

### Common Issues

#### Issue: "No repositories found"
**Solution**: Check Filter node conditions and GitHub API authentication

#### Issue: "Embedding failed"
**Solution**: Verify OpenAI API key and check quota limits

#### Issue: "LinkedIn post failed"
**Solution**: 
- Refresh LinkedIn OAuth token
- Check API rate limits (max 25 posts/day)
- Ensure post content meets LinkedIn requirements

#### Issue: "Agent generated invalid format"
**Solution**: 
- Review agent prompt for clarity
- Add output validation node before LinkedIn post
- Check LLM temperature (lower = more consistent)

### Enable Verbose Logging

In n8n settings:
```bash
N8N_LOG_LEVEL=verbose
```

## Cost Estimation

### Per Execution Costs

| Service | Usage | Cost |
|---------|-------|------|
| **OpenAI Embeddings** | ~500 files × 500 tokens | ~$0.01 |
| **Gemini Pro** | 1000 input + 150 output tokens | $0.00 (free tier) |
| **Groq Mixtral** | 500 tokens | $0.00 (free tier) |
| **GitHub API** | 5-10 requests | Free |
| **LinkedIn API** | 1 post | Free |

**Total per post**: ~$0.01 (mostly embeddings)

### Monthly Costs (Daily execution)

- **With Gemini + Groq (free tiers)**: ~$0.30/month (embeddings only)
- **With GPT-4 instead of Gemini**: ~$6/month

## Optimization Tips

### 1. Cache Embeddings

Embed files only when changed:

```javascript
// Check file hash before re-embedding
if (currentHash === previousHash) {
  skipEmbedding();
}
```

### 2. Incremental Updates

Only sync new/changed repositories:

```javascript
// Filter by updated_at date
filters: [{
  "updated_at": { "$gt": lastSyncDate }
}]
```

### 3. Batch File Processing

Process multiple files in single API call:

```javascript
// Instead of embedding one by one
const batches = chunkArray(files, 20);
for (const batch of batches) {
  await embedBatch(batch);
}
```

## Extending the Workflow

### Add Post Preview to Slack

Before publishing, send preview to Slack for approval:

1. Add **Slack** node between AI Agent and LinkedIn
2. Configure channel and message
3. Add **Wait for Webhook** for approval

### Generate Multiple Post Options

Have agent create 3 options, let you choose best:

1. Modify agent prompt: "Generate 3 different post options..."
2. Add **Switch** node to select best
3. Optional: Use second LLM to pick best option

### Add Analytics Tracking

Track which repositories generate most engagement:

1. After post published, store post URL in Data Table
2. Use LinkedIn API to fetch engagement metrics
3. Analyze which repo types perform best

### Support Multiple Languages

Generate posts in different languages:

1. Add language parameter to Data Table
2. Modify agent prompt: "Generate post in {{ $json.language }}"
3. Create separate workflows per language

## Security Considerations

### 1. Sensitive Data

The workflow may access sensitive code. Ensure:
- Only public repositories are processed
- Credentials are stored securely in n8n
- API keys have minimum required permissions

### 2. Content Filtering

Add validation before posting:

```javascript
// Check for sensitive patterns
const sensitivePatterns = [
  /password/i,
  /api[_-]?key/i,
  /secret/i
];

if (sensitivePatterns.some(p => p.test(content))) {
  throw new Error('Sensitive content detected');
}
```

### 3. Rate Limiting

Respect API limits:
- GitHub: 5,000 requests/hour
- LinkedIn: 25 posts/day per user
- OpenAI: Based on your tier

## Support

### Getting Help

- **n8n Community**: https://community.n8n.io
- **Documentation**: See `/docs` folder
- **Issues**: Open GitHub issue with workflow export

### Troubleshooting Checklist

- [ ] All credentials configured and valid
- [ ] Data Table created with correct schema
- [ ] Repository filter matches your repos  
- [ ] File extension filter includes your languages
- [ ] LinkedIn OAuth permissions include `w_member_social`
- [ ] API quotas not exceeded
- [ ] Workflow is activated

## License

MIT - See [LICENSE](../../LICENSE) for details
