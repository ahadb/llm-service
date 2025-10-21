# LLM Chat Service

A focused, production-ready LLM chat service built with FastAPI, PostgreSQL (psycopg2 with raw SQL), and Redis. This service provides a clean API for managing conversations and interacting with OpenAI's language models.

## Features

- 💬 **Chat API**: Send messages and receive AI-generated responses
- 📝 **Conversation Management**: Create, list, and delete conversations
- 🔒 **Rate Limiting**: Redis-based distributed rate limiting
- 💾 **Persistent Storage**: PostgreSQL database with raw SQL queries
- 🚀 **Fast & Scalable**: Built with FastAPI and async support
- 🐳 **Docker Support**: Full Docker Compose setup for easy deployment
- ⚡ **Raw SQL**: Direct psycopg2 queries for maximum performance and control

## Project Structure

```
llm-chat-service/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application
│   ├── config.py               # Settings and configuration
│   ├── database.py             # psycopg2 connection pool
│   ├── schemas.py              # Pydantic schemas
│   ├── dependencies.py         # Rate limiter and dependencies
│   ├── routers/
│   │   └── chat.py            # Chat endpoints
│   └── services/
│       ├── llm_service.py     # LLM API interactions
│       └── chat_service.py    # Business logic with raw SQL
├── tests/
├── schema.sql                  # Database schema
├── init_db.sh                  # Database initialization script
├── .env                        # Environment variables (create from .env.example)
├── .env.example               # Example environment variables
├── requirements.txt           # Python dependencies
├── docker-compose.yml         # Docker Compose configuration
├── Dockerfile                 # Docker image definition
└── README.md
```

## Prerequisites

- Python 3.11+
- PostgreSQL 15+
- Redis 7+
- OpenAI API key
- Docker & Docker Compose (optional, for containerized deployment)

## Quick Start

### Option 1: Docker Compose (Recommended)

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd llm-chat-service
   ```

2. **Create environment file**
   ```bash
   cp .env.example .env
   ```

3. **Edit `.env` and add your OpenAI API key**
   ```bash
   OPENAI_API_KEY=your-actual-api-key-here
   ```

4. **Start all services**
   ```bash
   docker-compose up -d
   ```
   
   The schema will be automatically applied on startup.

5. **Access the API**
   - API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs
   - Health Check: http://localhost:8000/health

### Option 2: Local Development

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd llm-chat-service
   ```

2. **Create and activate virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up PostgreSQL and Redis**
   - Install and start PostgreSQL
   - Install and start Redis
   - Create a database: `createdb chatdb`

5. **Create environment file**
   ```bash
   cp .env.example .env
   ```

6. **Edit `.env` with your configuration**
   ```bash
   DATABASE_URL=postgresql://postgres:postgres@localhost:5432/chatdb
   REDIS_URL=redis://localhost:6379
   OPENAI_API_KEY=your-actual-api-key-here
   ```

7. **Initialize the database schema**
   ```bash
   chmod +x init_db.sh
   ./init_db.sh
   ```
   
   Or manually:
   ```bash
   psql -U postgres -d chatdb -f schema.sql
   ```

8. **Start the application**
   ```bash
   uvicorn app.main:app --reload
   ```

9. **Access the API**
   - API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs

## API Endpoints

### Chat

**POST /api/v1/chat**
- Send a chat message and receive an AI response
- Request body:
  ```json
  {
    "message": "Hello, how are you?",
    "user_id": "user123",
    "conversation_id": 1  // Optional, omit for new conversation
  }
  ```
- Response:
  ```json
  {
    "conversation_id": 1,
    "user_message": {
      "id": 1,
      "conversation_id": 1,
      "role": "user",
      "content": "Hello, how are you?",
      "tokens_used": 0,
      "created_at": "2025-10-14T12:00:00"
    },
    "assistant_message": {
      "id": 2,
      "conversation_id": 1,
      "role": "assistant",
      "content": "I'm doing well, thank you! How can I help you today?",
      "tokens_used": 156,
      "created_at": "2025-10-14T12:00:01"
    }
  }
  ```

### Conversations

**GET /api/v1/conversations**
- List all conversations for a user
- Query parameters:
  - `user_id`: User identifier (required)
  - `page`: Page number (default: 1)
  - `page_size`: Results per page (default: 20, max: 100)

**GET /api/v1/conversations/{conversation_id}**
- Get a specific conversation with all messages
- Query parameters:
  - `user_id`: User identifier (required)

**DELETE /api/v1/conversations/{conversation_id}**
- Delete a conversation and all its messages
- Query parameters:
  - `user_id`: User identifier (required)

## Configuration

Environment variables (set in `.env`):

| Variable | Description | Default |
|----------|-------------|---------|
| `APP_NAME` | Application name | LLM Chat Service |
| `DEBUG` | Debug mode | False |
| `DATABASE_URL` | PostgreSQL connection string | postgresql://postgres:postgres@localhost:5432/chatdb |
| `REDIS_URL` | Redis connection string | redis://localhost:6379 |
| `OPENAI_API_KEY` | OpenAI API key | *Required* |
| `OPENAI_MODEL` | OpenAI model to use | gpt-3.5-turbo |
| `MAX_TOKENS` | Maximum tokens per response | 1000 |
| `TEMPERATURE` | Model temperature | 0.7 |
| `RATE_LIMIT_PER_MINUTE` | Requests per minute per user | 10 |
| `RATE_LIMIT_PER_HOUR` | Requests per hour per user | 100 |
| `CORS_ORIGINS` | Allowed CORS origins | http://localhost:3000,http://localhost:8000 |

## Database Schema

The database schema is defined in `schema.sql`. It includes:

- **conversations** table: Stores conversation metadata
  - id, user_id, title, created_at, updated_at
  - Indexes on user_id and (user_id, created_at)

- **messages** table: Stores individual chat messages
  - id, conversation_id, role, content, tokens_used, created_at
  - Foreign key to conversations with CASCADE delete
  - Indexes on conversation_id and (conversation_id, created_at)

### Database Migrations

For schema changes:

1. Edit `schema.sql` with your changes
2. Create a new migration SQL file (e.g., `migrations/001_add_column.sql`)
3. Apply manually:
   ```bash
   psql -U postgres -d chatdb -f migrations/001_add_column.sql
   ```

Or use the initialization script to reset (WARNING: drops all data):
```bash
./init_db.sh
```

## Rate Limiting

The service implements Redis-based rate limiting with two tiers:
- **Per-minute limit**: Prevents burst traffic (default: 10 requests/minute)
- **Per-hour limit**: Controls sustained usage (default: 100 requests/hour)

Rate limits are enforced per `user_id`. If Redis is unavailable, rate limiting is disabled (graceful degradation).

## Development

### Running Tests
```bash
pytest
```

### Code Formatting
```bash
black app/
```

### Type Checking
```bash
mypy app/
```

## Architecture

### Raw SQL with psycopg2

This service uses **raw SQL queries** with **psycopg2** instead of an ORM for:

✅ **Maximum Performance**: No ORM overhead  
✅ **Full Control**: Write optimized queries exactly as needed  
✅ **Transparency**: See exactly what SQL is being executed  
✅ **Simplicity**: No complex ORM abstractions to learn  

The `database.py` module provides:
- **Connection pooling** with ThreadedConnectionPool
- **Context manager** for automatic connection management
- **Helper functions** for executing queries (execute_query, execute_one)
- **RealDictCursor** for dict-like row access

Example query from the codebase:
```python
query = """
    SELECT id, user_id, title, created_at, updated_at
    FROM conversations
    WHERE user_id = %s
    ORDER BY updated_at DESC
    LIMIT %s OFFSET %s
"""
results = execute_query(connection, query, (user_id, limit, skip))
```

## Production Deployment

### Environment Setup
1. Set `DEBUG=False` in production
2. Use strong PostgreSQL credentials
3. Enable Redis authentication
4. Configure appropriate rate limits
5. Set up SSL/TLS termination (nginx, traefik, etc.)

### Scaling Considerations
- Run multiple app containers behind a load balancer
- Use managed PostgreSQL (AWS RDS, GCP Cloud SQL, etc.)
- Use managed Redis (AWS ElastiCache, Redis Cloud, etc.)
- Monitor token usage and implement cost controls
- Set up logging and monitoring (Prometheus, Grafana, etc.)

### Database Connection Pooling

The service uses a connection pool (1-20 connections). For high-traffic scenarios, adjust in `database.py`:
```python
self.connection_pool = psycopg2.pool.ThreadedConnectionPool(
    minconn=5,    # Increase minimum connections
    maxconn=50,   # Increase maximum connections
    dsn=settings.database_url
)
```

## Security

- Never commit `.env` files
- Rotate API keys regularly
- Use environment-specific configurations
- Implement authentication/authorization for production
- Validate and sanitize all user inputs (Pydantic handles this)
- Use parameterized queries to prevent SQL injection (always use `%s` placeholders)
- Set up CORS appropriately for your frontend domains

## Troubleshooting

### Database connection errors
- Ensure PostgreSQL is running
- Check `DATABASE_URL` in `.env`
- Verify database exists: `psql -l`
- Test connection: `psql postgresql://user:pass@host:port/dbname`

### Redis connection errors
- Ensure Redis is running: `redis-cli ping`
- Check `REDIS_URL` in `.env`

### OpenAI API errors
- Verify your API key is correct
- Check API quota and billing
- Monitor rate limits from OpenAI

### Docker issues
- Ensure Docker daemon is running
- Check logs: `docker-compose logs app`
- Rebuild: `docker-compose up --build`
- Reset database: Stop containers and remove volumes: `docker-compose down -v`

### Schema initialization issues
- Make sure PostgreSQL is ready before running schema.sql
- Check that the database exists: `psql -U postgres -l`
- Manually run schema: `psql -U postgres -d chatdb -f schema.sql`

## Performance Tips

1. **Query Optimization**: All queries use proper indexes
2. **Connection Pooling**: Reuses database connections efficiently
3. **Async Operations**: FastAPI handles concurrent requests well
4. **Pagination**: Large result sets are paginated
5. **Rate Limiting**: Prevents abuse and controls costs

## License

MIT

## Support

For issues and questions, please open an issue on GitHub.
