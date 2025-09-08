# Smart AI Portfolio Assistant

An intelligent chatbot for personal websites/portfolios that uses RAG (Retrieval Augmented Generation) to answer questions about your background, projects, and experience. Features polite email collection and automated thank-you messages.

## Features

- 🤖 **AI-Powered Conversations**: Uses Google Gemini, OpenAI, or Anthropic models
- 📚 **RAG Knowledge Base**: Automatically loads your portfolio data (PDF, Markdown, Text files)
- 📧 **Email Collection**: Politely asks for visitor emails after meaningful conversations
- 🔄 **Auto Thank-You**: Sends personalized thank-you emails via SendGrid or SMTP
- 🌐 **Real-time Chat**: WebSocket-based chat interface
- 🔧 **Admin Endpoints**: Refresh knowledge base and manage content
- 🗂️ **Multi-Format Support**: PDF, Markdown (.md), and Text (.txt) files

## Quick Start

### 1. Clone and Setup

```bash
git clone <your-repo-url>
cd "AI agent"
```

### 2. Create Virtual Environment

```bash
python -m venv langgraph
# On Windows:
langgraph\Scripts\activate
# On Mac/Linux:
source langgraph/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment

Copy the example environment file and configure it:

```bash
cp .env.example .env
```

Edit `.env` with your settings:

```env
# AI Provider Configuration
AI_PROVIDER=gemini  # Options: gemini, openai, anthropic
GEMINI_API_KEY=your_gemini_api_key_here

# Email Configuration (Choose SendGrid OR SMTP)
FROM_EMAIL=your@email.com
FROM_NAME=Your Name

# Option 1: SendGrid (Recommended)
SENDGRID_API_KEY=your_sendgrid_api_key

# Option 2: SMTP (Gmail example)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your@gmail.com
SMTP_PASSWORD=your_app_password

# Application Settings
CONVERSATION_THRESHOLD=3  # Ask for email after 3 messages
```

### 5. Add Your Data

Place your portfolio content in the `data/` folder:

```
data/
├── resume.pdf          # Your resume
├── projects.md         # Project descriptions
├── about.txt           # About section
└── contact.md          # Contact information
```

**Supported formats:** PDF, Markdown (.md), Text (.txt)

### 6. Run the Application

```bash
python run.py
```

The server will start at: **http://localhost:8000**

## API Keys Setup

### Google Gemini (Recommended)
1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Create a new API key
3. Add to `.env`: `GEMINI_API_KEY=your_key_here`

### OpenAI
1. Get API key from [OpenAI Platform](https://platform.openai.com/api-keys)
2. Add to `.env`: `OPENAI_API_KEY=your_key_here`

### SendGrid (Email Service)
1. Sign up at [SendGrid](https://sendgrid.com/)
2. Create an API key with "Mail Send" permissions
3. Add to `.env`: `SENDGRID_API_KEY=your_key_here`

### Gmail SMTP (Alternative to SendGrid)
1. Enable 2-Factor Authentication on your Gmail account
2. Generate an App Password: Google Account → Security → App passwords
3. Use the 16-character app password in `.env`

## Usage

### Chat Interface
- Open http://localhost:8000 in your browser
- Start chatting with the AI about your portfolio
- After 3-4 messages, it will politely ask for the visitor's email
- Automatic thank-you email will be sent

### Admin Endpoints

Access these URLs while the server is running:

- **Force Refresh**: `http://localhost:8000/admin/force-refresh`
  - Completely rebuilds the knowledge base
- **Reload Documents**: `http://localhost:8000/admin/reload-documents`  
  - Adds new documents to existing knowledge base
- **Knowledge Sources**: `http://localhost:8000/admin/knowledge-sources`
  - Lists all loaded files
- **Health Check**: `http://localhost:8000/health`
  - Shows system status and configuration

### Testing RAG System

Test your knowledge base directly:
```
http://localhost:8000/admin/test-rag?query=What projects have you worked on?
```

## Configuration Options

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `AI_PROVIDER` | AI service (gemini/openai/anthropic) | gemini |
| `CONVERSATION_THRESHOLD` | Messages before email ask | 4 |
| `HOST` | Server host | localhost |
| `PORT` | Server port | 8000 |
| `DEBUG` | Debug mode | true |

### Customizing Email Flow

Edit `config/settings.py` to adjust:
- When to ask for email (`conversation_threshold`)
- Email templates in `src/email_service.py`
- Conversation logic in `src/simple_agent.py`

## Deployment

### Local Development
```bash
python run.py
```

### Production (Basic)
```bash
# Install production server
pip install gunicorn

# Run with gunicorn
gunicorn -w 4 -k uvicorn.workers.UvicornWorker src.main:app --bind 0.0.0.0:8000
```

### Docker (Optional)
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["python", "run.py"]
```

## Troubleshooting

### Common Issues

**"No documents found"**
- Check that files are in the `data/` folder
- Ensure files have supported extensions (.pdf, .md, .txt)
- Visit `/admin/knowledge-sources` to see loaded files

**Email not sending**
- Verify API keys in `.env`
- Check `/health` endpoint for email configuration status
- For Gmail SMTP, ensure you're using an App Password, not your regular password

**"name 'self' is not defined"**
- This was a syntax error that should be fixed
- Restart the application after any code changes

**Vector database locked (Windows)**
- Close the application completely
- Delete the `data/vectordb/` folder
- Restart the application

### Fresh Data Reload

If you update your data files and the chatbot still uses old information:
1. Restart the application (it rebuilds fresh on startup)
2. Or visit: `http://localhost:8000/admin/force-refresh`

## File Structure

```
AI agent/
├── src/
│   ├── main.py              # FastAPI server & WebSocket chat
│   ├── rag_system.py        # Document loading & vector search
│   ├── simple_agent.py      # Conversation logic
│   ├── email_service.py     # Email sending (SendGrid/SMTP)
│   └── ai_provider.py       # AI model integration
├── config/
│   └── settings.py          # Configuration management
├── data/                    # Your portfolio content (PDF/MD/TXT)
├── requirements.txt         # Python dependencies
├── run.py                   # Application launcher
└── .env                     # Environment configuration
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

MIT License - feel free to use this for your own portfolio!

## Support

For issues or questions:
1. Check the troubleshooting section above
2. Review the admin endpoints for debugging
3. Check application logs in `app.log`
4. Open an issue in the repository

---

**Happy chatting!** 🤖✨
- Professional landing pages
- Contact forms

Visitors will experience natural conversations while the system intelligently guides toward email collection for networking purposes.
