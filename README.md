# YouTube Winning Pattern Detector Backend (MVP v1)

A FastAPI backend that uses AgentBay (browser automation) to scrape YouTube search results and generates "winning title templates" using OpenAI.

## Features
- **Strict YouTube Collection**: Scrapes Top 2 search results + module/fallback videos.
- **AgentBay Integration**: Uses remote browser sessions via `agentbay` SDK + `playwright`.
- **Indonesian Context**: Enforced `gl=ID`, `hl=id` and specialized view count parsing.
- **AI Templates**: Generates 10 reusable title templates from collected data.
- **Background Jobs**: Non-blocking collection process.

## Prerequisites
- Docker & Docker Compose
- Supabase Project (Postgres Database)
- AgentBay API Key
- OpenAI API Key

## Setup

1. **Clone the repository**
2. **Configure Environment Variables**
   Create a `.env` file in the root directory:
   ```env
   DATABASE_URL="postgresql://user:password@host:port/dbname"
   AGENTBAY_API_KEY="your_agentbay_key"
   OPENAI_API_KEY="sk-..."
   OPENAI_MODEL="gpt-4o"
   ```

3. **Run with Docker**
   ```bash
   docker-compose up --build -d
   ```
   The API will be available at `http://localhost:8000`.

## API Usage

### 1. Trigger Collection
**POST** `/api/collect/youtube`
```json
{
  "keyword": "cara membuat website",
  "force_refresh": false
}
```
**Response:**
```json
{
  "job_id": "uuid...",
  "status": "queued",
  "cached": false
}
```

### 2. Check Status & Results
**GET** `/api/collect/status/{job_id}`

Returns the collected videos and generated templates once `status` is "success".

## Deployment (EasyPanel)

1. **Create App** in EasyPanel.
2. **Source**: Connect your Git repository.
3. **Build settings**:
   - Dockerfile path: `./Dockerfile`
4. **Environment Variables**:
   - Add all variables from `.env`.
5. **Deploy**.

## Developer Notes
- **AgentBay**: The service at `app/services/agentbay.py` creates a remote browser session.
- **Playwright**: Connects to the remote session via CDP URL to perform scraping.
- **Parsers**: `app/utils/views_parser.py` handles "1,2 jt" style Indonesian formats.
