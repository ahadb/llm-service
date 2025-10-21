# Demo Scripts

Manual demonstration scripts for showcasing application features.

## 📁 Contents

- `test_cache.py` - Demonstrates caching functionality
- `test_conversation.py` - Demonstrates conversation continuity

## 🎯 Purpose

These scripts are for **demonstration and manual testing**, not automated testing.

### Differences from Unit Tests

| Feature | Demo Scripts | Unit Tests (`tests/`) |
|---------|--------------|----------------------|
| **Purpose** | Show features to users | Verify code correctness |
| **Requires** | Running server + services | Nothing (uses mocks) |
| **Speed** | Slow (real API calls) | Fast (mocked) |
| **When to use** | Demos, interviews, manual QA | Development, CI/CD |
| **Execution** | Manual (`python demo/xxx.py`) | Automated (`pytest`) |

## 🚀 Usage

### Prerequisites

1. Server must be running:
   ```bash
   uvicorn app.main:app --reload
   ```

2. Services must be available:
   - PostgreSQL (with schema)
   - Redis (optional)
   - OpenAI API key configured

### Run Demos

```bash
# Cache demonstration
python demo/test_cache.py

# Conversation demonstration
python demo/test_conversation.py
```

## 📝 Demo Scripts

### `test_cache.py`

**Demonstrates:**
- Cache miss on first request (~3s)
- Cache hit on second request (~50ms)
- 30-60x speed improvement
- Cost savings calculation
- Cache statistics

**Perfect for:**
- Showing caching value in interviews
- Explaining cost optimization
- Demonstrating performance improvements

### `test_conversation.py`

**Demonstrates:**
- Creating a new conversation
- Continuing an existing conversation
- Conversation history retrieval
- Message ordering

**Perfect for:**
- Showing conversation flow
- Explaining context management
- Demonstrating API usage

## 🎓 For Interviews

Use these scripts to:
1. **Live demo** - Show the API in action
2. **Explain architecture** - Walk through the flow
3. **Discuss optimizations** - Point out caching benefits
4. **Answer questions** - Real behavior vs mocked tests

## ⚡ Quick Demo

```bash
# Terminal 1: Start server
uvicorn app.main:app --reload

# Terminal 2: Run cache demo
python demo/test_cache.py
```

**Expected output:**
```
🧪 TESTING CACHE FUNCTIONALITY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1️⃣ FIRST REQUEST (Cache Miss)
   ⏱️  Response Time: 3.24s
   📦 Cached: False

2️⃣ SECOND REQUEST (Cache Hit)
   ⏱️  Response Time: 0.05s
   📦 Cached: True

📊 Speed Improvement: 64.8x faster!
```

## 🔄 Relationship with Tests

```
demo/                           # Manual, real API calls
├── test_cache.py              # Demo caching behavior
└── test_conversation.py       # Demo conversations

tests/                          # Automated, mocked
├── test_cache_service.py      # Unit tests for cache
└── test_cache_integration.py  # Integration tests

Purpose: DIFFERENT but COMPLEMENTARY
```

## ✅ When to Use Each

### Use Demo Scripts When:
- ✅ Giving a presentation or interview
- ✅ Manually testing new features
- ✅ Showing real-world behavior
- ✅ Demonstrating to stakeholders

### Use Unit Tests When:
- ✅ Running CI/CD pipeline
- ✅ Verifying code changes
- ✅ Running pre-commit checks
- ✅ Measuring code coverage

## 📦 Summary

- **Demo scripts** = Show & tell
- **Unit tests** = Verify & validate

Both are valuable, just for different purposes! 🚀

