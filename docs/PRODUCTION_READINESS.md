# Production Readiness Guide

## Overview

Moving from prototype to production requires addressing reliability, security, observability, and scalability. This guide covers the complete production checklist for AI workflow systems.

## Pre-Production Checklist

- [ ] **Error Handling**: All failure modes handled gracefully
- [ ] **Monitoring**: Metrics and alerts configured
- [ ] **Security**: API keys secured, data sanitized
- [ ] **Testing**: Integration tests passing
- [ ] **Documentation**: Runbooks and troubleshooting guides
- [ ] **Backup**: Data and configuration backed up
- [ ] **Rate Limiting**: API limits respected
- [ ] **Cost Controls**: Budget alerts configured
- [ ] **Scaling Plan**: Capacity planning completed

## Error Handling and Resilience

### Retry Strategies

```javascript
// n8n HTTP Request Node - Retry Configuration
{
  "type": "httpRequest",
  "parameters": {
    "url": "https://api.github.com/repos/...",
    "options": {
      "retry": {
        "maxTries": 3,
        "waitBetweenTries": 1000  // 1 second
      }
    }
  }
}
```

### Exponential Backoff

```javascript
// Custom retry logic with exponential backoff
async function retryWithBackoff(fn, maxRetries = 3) {
  for (let i = 0; i < maxRetries; i++) {
    try {
      return await fn();
    } catch (error) {
      if (i === maxRetries - 1) throw error;
      
      const delay = Math.min(1000 * Math.pow(2, i), 10000);
      await sleep(delay);
    }
  }
}

// Usage
const result = await retryWithBackoff(async () => {
  return await generateLinkedInPost(repository);
});
```

### Circuit Breaker Pattern

```javascript
class CircuitBreaker {
  constructor(threshold = 5, timeout = 60000) {
    this.failureCount = 0;
    this.threshold = threshold;
    this.timeout = timeout;
    this.state = 'CLOSED';  // CLOSED, OPEN, HALF_OPEN
    this.nextAttempt = Date.now();
  }
  
  async execute(fn) {
    if (this.state === 'OPEN') {
      if (Date.now() < this.nextAttempt) {
        throw new Error('Circuit breaker is OPEN');
      }
      this.state = 'HALF_OPEN';
    }
    
    try {
      const result = await fn();
      this.onSuccess();
      return result;
    } catch (error) {
      this.onFailure();
      throw error;
    }
  }
  
  onSuccess() {
    this.failureCount = 0;
    this.state = 'CLOSED';
  }
  
  onFailure() {
    this.failureCount++;
    if (this.failureCount >= this.threshold) {
      this.state = 'OPEN';
      this.nextAttempt = Date.now() + this.timeout;
    }
  }
}

// Usage
const breaker = new CircuitBreaker(5, 60000);
const result = await breaker.execute(() => callExternalAPI());
```

### Error Notification

```javascript
// Slack notification on critical errors
{
  "type": "slack",
  "parameters": {
    "channel": "#alerts",
    "text": "🚨 Workflow Error\n\nWorkflow: LinkedIn Automation\nError: {{ $json.error.message }}\nTimestamp: {{ $now }}\nRepository: {{ $('HTTP Request').json.name }}"
  },
  "conditions": {
    "errorOccurred": true
  }
}
```

## Monitoring and Observability

### Key Metrics to Track

#### 1. Workflow Execution Metrics

```javascript
const workflowMetrics = {
  // Performance
  executionTime: "45s",
  avgExecutionTime: "42s",
  p95ExecutionTime: "67s",
  
  // Reliability
  successRate: 0.96,
  failureRate: 0.04,
  retryRate: 0.08,
  
  // Volume
  executionsToday: 24,
  executionsThisMonth: 720
};
```

#### 2. LLM Metrics

```javascript
const llmMetrics = {
  // Cost
  totalTokensUsed: 1_250_000,
  costPerRequest: "$0.08",
  monthlyLLMCost: "$156",
  
  // Performance
  avgLatency: "2.3s",
  p95Latency: "4.1s",
  
  // Quality
  validationFailureRate: 0.02,
  avgOutputLength: 112
};
```

#### 3. RAG Metrics

```javascript
const ragMetrics = {
  // Vector Store
  totalDocuments: 15_420,
  avgChunkSize: 856,
  embeddingGenerationTime: "12s",
  
  // Retrieval
  avgSearchLatency: "85ms",
  avgChunksRetrieved: 5,
  cacheHitRate: 0.73
};
```

### Monitoring Implementation

#### Option 1: n8n Built-in Monitoring

```javascript
// Access via n8n UI
Executions → Filter by Status (Error/Success/Running)
Settings → Log Level → Set to "Verbose" for debugging
```

#### Option 2: External Monitoring (Prometheus + Grafana)

```yaml
# docker-compose.yml
services:
  prometheus:
    image: prom/prometheus:latest
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
    ports:
      - "9090:9090"
  
  grafana:
    image: grafana/grafana:latest
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
```

```yaml
# prometheus.yml
scrape_configs:
  - job_name: 'n8n'
    static_configs:
      - targets: ['n8n:5678']
    metrics_path: '/metrics'
    scrape_interval: 15s
```

#### Option 3: Application Performance Monitoring (APM)

```javascript
// Example: Integrate with DataDog
const StatsD = require('node-statsd');
const client = new StatsD({ host: 'datadog-agent' });

// Track custom metrics in n8n Code nodes
client.increment('workflow.execution.success');
client.timing('workflow.execution.duration', executionTime);
client.gauge('workflow.cost.total', totalCost);
```

### Alerting Rules

```yaml
# Example Prometheus alerts
groups:
  - name: workflow_alerts
    rules:
      - alert: HighFailureRate
        expr: rate(workflow_failures[5m]) > 0.1
        for: 5m
        annotations:
          summary: "Workflow failure rate above 10%"
      
      - alert: HighCost
        expr: sum(llm_cost_dollars) > 50
        for: 1h
        annotations:
          summary: "LLM costs exceed $50/hour"
      
      - alert: SlowExecution
        expr: workflow_duration_seconds > 120
        for: 5m
        annotations:
          summary: "Workflow taking longer than 2 minutes"
```

## Security Best Practices

### 1. API Key Management

```javascript
// WRONG: Hardcoded credentials
const openaiKey = "sk-1234567890";

// RIGHT: Use n8n credentials system
// Configure in: Settings → Credentials → Add New
// Reference in nodes via credential selector
{
  "credentials": {
    "openAiApi": {
      "id": "YOUR_CREDENTIAL_ID",
      "name": "OpenAI Account"
    }
  }
}
```

### 2. Environment Variables

```bash
# docker/.env
N8N_ENCRYPTION_KEY=your-encryption-key-here
WEBHOOK_URL=https://your-domain.com
N8N_PROTOCOL=https
N8N_HOST=your-domain.com

# API Keys (stored in n8n credentials, not .env)
# OPENAI_API_KEY - stored via n8n UI
# GITHUB_TOKEN - stored via n8n UI
# LINKEDIN_CLIENT_ID - stored via n8n UI
```

### 3. Data Sanitization

```javascript
// Before sending to LLM or external APIs
function sanitizeData(text) {
  return text
    // Remove email addresses
    .replace(/\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b/g, '[EMAIL]')
    // Remove API keys
    .replace(/sk-[a-zA-Z0-9]{32,}/g, '[API_KEY]')
    .replace(/ghp_[a-zA-Z0-9]{36,}/g, '[GITHUB_TOKEN]')
    // Remove common secret patterns
    .replace(/[A-Za-z0-9]{20,}/g, (match) => {
      return match.toLowerCase().includes('secret') ? '[SECRET]' : match;
    });
}
```

### 4. Rate Limiting

```javascript
// Implement rate limiting for API calls
class RateLimiter {
  constructor(maxRequests, timeWindow) {
    this.maxRequests = maxRequests;
    this.timeWindow = timeWindow;
    this.requests = [];
  }
  
  async acquire() {
    const now = Date.now();
    this.requests = this.requests.filter(t => now - t < this.timeWindow);
    
    if (this.requests.length >= this.maxRequests) {
      const oldestRequest = this.requests[0];
      const waitTime = this.timeWindow - (now - oldestRequest);
      await sleep(waitTime);
      return this.acquire();
    }
    
    this.requests.push(now);
  }
}

// Usage
const githubLimiter = new RateLimiter(5000, 3600000); // 5000/hour
const openaiLimiter = new RateLimiter(3500, 60000);   // 3500/minute

await githubLimiter.acquire();
const repos = await fetchGitHubRepos();
```

### 5. Access Control

```javascript
// n8n webhook authentication
{
  "type": "webhook",
  "parameters": {
    "path": "linkedin-automation",
    "authentication": "headerAuth",
    "headerAuth": {
      "name": "X-API-Key",
      "value": "={{ $credentials.apiKey }}"
    }
  }
}
```

## Deployment Strategies

### Development

```bash
# Local development
npm install -g n8n
n8n start

# Access at http://localhost:5678
```

### Staging

```yaml
# docker-compose.staging.yml
version: '3.8'
services:
  n8n:
    image: n8nio/n8n:latest
    ports:
      - "5678:5678"
    environment:
      - N8N_BASIC_AUTH_ACTIVE=true
      - N8N_BASIC_AUTH_USER=admin
      - N8N_BASIC_AUTH_PASSWORD=${N8N_PASSWORD}
      - EXECUTIONS_DATA_SAVE_ON_SUCCESS=all
    volumes:
      - n8n_data:/home/node/.n8n
  
  postgres:
    image: postgres:15
    environment:
      - POSTGRES_DB=n8n
      - POSTGRES_USER=n8n
      - POSTGRES_PASSWORD=${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  n8n_data:
  postgres_data:
```

### Production

```yaml
# docker-compose.prod.yml
version: '3.8'
services:
  n8n:
    image: n8nio/n8n:latest
    restart: always
    ports:
      - "5678:5678"
    environment:
      - DB_TYPE=postgresdb
      - DB_POSTGRESDB_HOST=postgres
      - DB_POSTGRESDB_PORT=5432
      - DB_POSTGRESDB_DATABASE=n8n
      - DB_POSTGRESDB_USER=n8n
      - DB_POSTGRESDB_PASSWORD=${DB_PASSWORD}
      - N8N_ENCRYPTION_KEY=${ENCRYPTION_KEY}
      - N8N_PROTOCOL=https
      - N8N_HOST=${DOMAIN}
      - WEBHOOK_URL=https://${DOMAIN}/
      - EXECUTIONS_DATA_SAVE_ON_SUCCESS=all
      - EXECUTIONS_DATA_SAVE_ON_ERROR=all
      - EXECUTIONS_DATA_SAVE_MANUAL_EXECUTIONS=true
    volumes:
      - n8n_data:/home/node/.n8n
    depends_on:
      - postgres
  
  postgres:
    image: postgres:15
    restart: always
    environment:
      - POSTGRES_DB=n8n
      - POSTGRES_USER=n8n
      - POSTGRES_PASSWORD=${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
  
  nginx:
    image: nginx:alpine
    restart: always
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - ./ssl:/etc/nginx/ssl
    depends_on:
      - n8n

volumes:
  n8n_data:
  postgres_data:
```

## Backup and Recovery

### Automated Backups

```bash
#!/bin/bash
# scripts/backup-n8n.sh

BACKUP_DIR="/backups/n8n"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

# Backup PostgreSQL database
docker exec n8n-postgres pg_dump -U n8n n8n > "$BACKUP_DIR/db_$TIMESTAMP.sql"

# Backup n8n data directory
docker cp n8n:/home/node/.n8n "$BACKUP_DIR/n8n_data_$TIMESTAMP"

# Compress
tar -czf "$BACKUP_DIR/n8n_backup_$TIMESTAMP.tar.gz" \
  "$BACKUP_DIR/db_$TIMESTAMP.sql" \
  "$BACKUP_DIR/n8n_data_$TIMESTAMP"

# Clean up
rm -rf "$BACKUP_DIR/db_$TIMESTAMP.sql" "$BACKUP_DIR/n8n_data_$TIMESTAMP"

# Retain last 30 days
find "$BACKUP_DIR" -name "n8n_backup_*.tar.gz" -mtime +30 -delete

echo "Backup completed: n8n_backup_$TIMESTAMP.tar.gz"
```

```cron
# Schedule daily backups
0 2 * * * /path/to/scripts/backup-n8n.sh
```

### Recovery Procedure

```bash
#!/bin/bash
# scripts/restore-n8n.sh

BACKUP_FILE=$1

# Extract backup
tar -xzf "$BACKUP_FILE" -C /tmp/

# Restore database
cat /tmp/db_*.sql | docker exec -i n8n-postgres psql -U n8n n8n

# Restore n8n data
docker cp /tmp/n8n_data_*/.n8n n8n:/home/node/

# Restart n8n
docker restart n8n

echo "Restore completed"
```

## Cost Optimization

### 1. LLM Cost Management

```javascript
// Track costs per request
const pricing = {
  'gpt-4-turbo': { input: 10, output: 30 },      // $/1M tokens
  'gemini-pro': { input: 0, output: 0 },          // Free tier
  'claude-sonnet': { input: 3, output: 15 },
  'groq-mixtral': { input: 0.27, output: 0.27 }
};

function calculateCost(model, inputTokens, outputTokens) {
  const modelPricing = pricing[model];
  return (
    (inputTokens / 1_000_000) * modelPricing.input +
    (outputTokens / 1_000_000) * modelPricing.output
  );
}

// Log costs
console.log(`Request cost: $${calculateCost('gpt-4-turbo', 1500, 300).toFixed(4)}`);
```

### 2. Caching Strategy

```javascript
// Implement caching for embeddings
const embeddingCache = new Map();

async function getCachedEmbedding(text) {
  const hash = hashText(text);
  
  if (embeddingCache.has(hash)) {
    console.log('Cache hit - saving $0.00001');
    return embeddingCache.get(hash);
  }
  
  const embedding = await generateEmbedding(text);
  embeddingCache.set(hash, embedding);
  return embedding;
}

// Estimated savings: 70% reduction when processing similar content
```

### 3. Budget Alerts

```javascript
// Track daily spend
const dailyBudget = 10; // $10/day
let dailySpend = 0;

function checkBudget(cost) {
  dailySpend += cost;
  
  if (dailySpend > dailyBudget * 0.8) {
    sendAlert(`Warning: 80% of daily budget used ($${dailySpend.toFixed(2)})`);
  }
  
  if (dailySpend > dailyBudget) {
    throw new Error(`Daily budget exceeded: $${dailySpend.toFixed(2)}`);
  }
}
```

## Scaling Strategies

### Horizontal Scaling

```yaml
# docker-compose.scale.yml
version: '3.8'
services:
  n8n:
    image: n8nio/n8n:latest
    deploy:
      replicas: 3  # Run 3 instances
      resources:
        limits:
          cpus: '1'
          memory: 2G
    environment:
      - EXECUTIONS_MODE=queue
      - QUEUE_BULL_REDIS_HOST=redis
  
  redis:
    image: redis:alpine
    ports:
      - "6379:6379"
  
  postgres:
    image: postgres:15
    # Shared database for all n8n instances
```

### Vertical Scaling

```yaml
# Increase resources for single instance
services:
  n8n:
    deploy:
      resources:
        limits:
          cpus: '4'
          memory: 8G
        reservations:
          cpus: '2'
          memory: 4G
```

### Queue-Based Processing

```javascript
// Use Bull for job queues
const Queue = require('bull');
const workflowQueue = new Queue('workflows', 'redis://localhost:6379');

// Add jobs to queue
workflowQueue.add('process-repository', {
  owner: 'user',
  name: 'repo'
});

// Process jobs
workflowQueue.process('process-repository', async (job) => {
  return await processRepository(job.data);
});
```

## Disaster Recovery Plan

### Runbook Template

```markdown
# Incident Response Runbook

## Workflow Failures

### Symptoms
- Success rate < 90%
- Multiple execution errors

### Diagnosis
1. Check n8n execution logs
2. Review error messages
3. Test API endpoints manually

### Resolution
1. If API rate limit: Wait and retry
2. If credential expired: Refresh OAuth tokens
3. If LLM error: Switch to backup model
4. If data corruption: Restore from backup

### Prevention
- Implement better error handling
- Add health checks
- Set up alerting

## Performance Degradation

### Symptoms
- Execution time > 2 minutes
- High latency

### Diagnosis
1. Check database query performance
2. Review vector store latency
3. Monitor LLM API response times

### Resolution
1. Optimize database queries
2. Add caching layer
3. Scale horizontally

## Security Incidents

### Symptoms
- Unauthorized access attempts
- Suspicious API usage

### Resolution
1. Rotate all API keys immediately
2. Review access logs
3. Update firewall rules
4. Enable 2FA on all accounts
```

## Health Checks

```javascript
// Implement health check endpoint
{
  "type": "webhook",
  "path": "health",
  "method": "GET",
  "response": {
    "status": "healthy",
    "timestamp": "{{ $now }}",
    "checks": {
      "database": "{{ $checkDatabase() }}",
      "vectorStore": "{{ $checkVectorStore() }}",
      "llmAPI": "{{ $checkLLMAPI() }}"
    }
  }
}
```

## Compliance and Governance

### Data Retention

```sql
-- Automatically delete old executions
DELETE FROM execution_entity 
WHERE finished_at < NOW() - INTERVAL '90 days'
  AND mode = 'manual';
```

### Audit Logging

```javascript
// Log all important actions
{
  "type": "dataTable",
  "operation": "insert",
  "table": "audit_log",
  "data": {
    "workflow": "linkedin-automation",
    "action": "post_published",
    "user": "system",
    "timestamp": "{{ $now }}",
    "details": "{{ $json }}"
  }
}
```

## Production Checklist

Before going live:

- [ ] **Testing**: All integration tests pass
- [ ] **Monitoring**: Dashboards configured
- [ ] **Alerts**: Critical alerts set up
- [ ] **Backups**: Automated backups running
- [ ] **Security**: All credentials secured
- [ ] **Documentation**: Runbooks complete
- [ ] **Scaling**: Capacity plan documented
- [ ] **Budget**: Cost controls in place
- [ ] **Compliance**: Data policies implemented
- [ ] **Team Training**: On-call team trained

## Next Steps

- Implement [monitoring dashboard](https://grafana.com/grafana/dashboards/)
- Set up [alerting rules](#alerting-rules)
- Review [security checklist](#security-best-practices)
- Test [disaster recovery](#disaster-recovery-plan)
- Optimize [costs](#cost-optimization)
