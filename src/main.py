from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
import json
import logging
from typing import Dict, List
import uuid
import sys
from pathlib import Path

# Load environment variables first
from dotenv import load_dotenv
load_dotenv()

# Add src to path for imports
src_path = Path(__file__).parent
sys.path.insert(0, str(src_path.parent))

from src.simple_agent import ConversationAgent
from src.rag_system import RAGSystem
from src.email_service import EmailService
from config.settings import settings

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Smart Portfolio Assistant", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global instances - will be initialized lazily
conversation_agent = None
rag_system = None
email_service = None

def get_conversation_agent():
    """Get or create conversation agent instance"""
    global conversation_agent
    if conversation_agent is None:
        conversation_agent = ConversationAgent()
    return conversation_agent

def get_rag_system():
    """Get or create RAG system instance"""
    global rag_system
    if rag_system is None:
        rag_system = RAGSystem()
    return rag_system

def get_email_service():
    """Get or create email service instance"""
    global email_service
    if email_service is None:
        email_service = EmailService()
    return email_service

# Store active conversations
active_conversations: Dict[str, dict] = {}

class ChatMessage(BaseModel):
    message: str

class EmailSubmission(BaseModel):
    email: EmailStr
    conversation_id: str

@app.get("/", response_class=HTMLResponse)
async def get_homepage():
    """Serve the main chat interface"""
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Portfolio Assistant</title>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            body {
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                margin: 0;
                padding: 0;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                height: 100vh;
                display: flex;
                justify-content: center;
                align-items: center;
            }
            .chat-container {
                width: 90%;
                max-width: 800px;
                height: 80vh;
                background: white;
                border-radius: 15px;
                box-shadow: 0 20px 40px rgba(0,0,0,0.1);
                display: flex;
                flex-direction: column;
                overflow: hidden;
            }
            .chat-header {
                background: #4f46e5;
                color: white;
                padding: 20px;
                text-align: center;
            }
            .chat-header h1 {
                margin: 0;
                font-size: 24px;
            }
            .chat-header p {
                margin: 5px 0 0 0;
                opacity: 0.9;
            }
            .chat-messages {
                flex: 1;
                padding: 20px;
                overflow-y: auto;
                background: #f8fafc;
            }
            .message {
                margin-bottom: 15px;
                display: flex;
                align-items: flex-start;
            }
            .message.user {
                justify-content: flex-end;
            }
            .message.assistant {
                justify-content: flex-start;
            }
            .message-content {
                max-width: 70%;
                padding: 12px 16px;
                border-radius: 18px;
                word-wrap: break-word;
            }
            .message.user .message-content {
                background: #4f46e5;
                color: white;
            }
            .message.assistant .message-content {
                background: white;
                color: #1f2937;
                border: 1px solid #e5e7eb;
            }
            .chat-input-container {
                padding: 20px;
                background: white;
                border-top: 1px solid #e5e7eb;
            }
            .input-group {
                display: flex;
                gap: 10px;
            }
            .chat-input {
                flex: 1;
                padding: 12px 16px;
                border: 2px solid #e5e7eb;
                border-radius: 25px;
                outline: none;
                font-size: 16px;
            }
            .chat-input:focus {
                border-color: #4f46e5;
            }
            .send-button {
                padding: 12px 24px;
                background: #4f46e5;
                color: white;
                border: none;
                border-radius: 25px;
                cursor: pointer;
                font-size: 16px;
                font-weight: 600;
            }
            .send-button:hover {
                background: #4338ca;
            }
            .send-button:disabled {
                background: #9ca3af;
                cursor: not-allowed;
            }
            .email-modal {
                display: none;
                position: fixed;
                top: 0;
                left: 0;
                width: 100%;
                height: 100%;
                background: rgba(0,0,0,0.5);
                z-index: 1000;
            }
            .email-modal-content {
                position: absolute;
                top: 50%;
                left: 50%;
                transform: translate(-50%, -50%);
                background: white;
                padding: 30px;
                border-radius: 15px;
                width: 90%;
                max-width: 400px;
            }
            .email-input {
                width: 100%;
                padding: 12px;
                border: 2px solid #e5e7eb;
                border-radius: 8px;
                margin: 15px 0;
                font-size: 16px;
            }
            .modal-buttons {
                display: flex;
                gap: 10px;
                margin-top: 20px;
            }
            .modal-button {
                flex: 1;
                padding: 12px;
                border: none;
                border-radius: 8px;
                cursor: pointer;
                font-size: 16px;
                font-weight: 600;
            }
            .modal-button.primary {
                background: #4f46e5;
                color: white;
            }
            .modal-button.secondary {
                background: #e5e7eb;
                color: #1f2937;
            }
            .typing-indicator {
                display: none;
                align-items: center;
                margin-bottom: 15px;
            }
            .typing-dots {
                display: flex;
                gap: 4px;
                margin-left: 10px;
            }
            .typing-dot {
                width: 8px;
                height: 8px;
                background: #9ca3af;
                border-radius: 50%;
                animation: typing 1.4s infinite ease-in-out;
            }
            .typing-dot:nth-child(1) { animation-delay: -0.32s; }
            .typing-dot:nth-child(2) { animation-delay: -0.16s; }
            @keyframes typing {
                0%, 80%, 100% { transform: scale(0.8); opacity: 0.5; }
                40% { transform: scale(1); opacity: 1; }
            }
        </style>
    </head>
    <body>
        <div class="chat-container">
            <div class="chat-header">
                <h1>Portfolio Assistant</h1>
                <p>Ask me anything about this portfolio!</p>
            </div>
            <div class="chat-messages" id="chatMessages">
                <div class="message assistant">
                    <div class="message-content">
                        Hi! I'm here to help you learn more about this portfolio. What would you like to know?
                    </div>
                </div>
            </div>
            <div class="typing-indicator" id="typingIndicator">
                <div class="message assistant">
                    <div class="message-content">
                        <div class="typing-dots">
                            <div class="typing-dot"></div>
                            <div class="typing-dot"></div>
                            <div class="typing-dot"></div>
                        </div>
                    </div>
                </div>
            </div>
            <div class="chat-input-container">
                <div class="input-group">
                    <input type="text" class="chat-input" id="chatInput" placeholder="Type your message..." />
                    <button class="send-button" id="sendButton">Send</button>
                </div>
            </div>
        </div>

        <div class="email-modal" id="emailModal">
            <div class="email-modal-content">
                <h3>Stay in Touch!</h3>
                <p>I'd love to send you a thank you note. Please share your email:</p>
                <input type="email" class="email-input" id="emailInput" placeholder="your@email.com" />
                <div class="modal-buttons">
                    <button class="modal-button secondary" id="skipEmail">Skip</button>
                    <button class="modal-button primary" id="submitEmail">Submit</button>
                </div>
            </div>
        </div>

        <script>
            let ws = null;
            let conversationId = null;
            let isWaitingForEmail = false;

            function connectWebSocket() {
                const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
                ws = new WebSocket(`${protocol}//${window.location.host}/ws`);
                
                ws.onopen = function(event) {
                    console.log('WebSocket connected');
                };

                ws.onmessage = function(event) {
                    const data = JSON.parse(event.data);
                    handleMessage(data);
                };

                ws.onclose = function(event) {
                    console.log('WebSocket disconnected');
                    setTimeout(connectWebSocket, 3000);
                };

                ws.onerror = function(error) {
                    console.error('WebSocket error:', error);
                };
            }

            function handleMessage(data) {
                if (data.type === 'conversation_started') {
                    conversationId = data.conversation_id;
                } else if (data.type === 'message') {
                    hideTypingIndicator();
                    addMessage('assistant', data.content);
                } else if (data.type === 'email_request') {
                    hideTypingIndicator();
                    addMessage('assistant', data.content);
                    isWaitingForEmail = true;
                    // Switch input to email capture inline (no popup)
                    const inputEl = document.getElementById('chatInput');
                    inputEl.placeholder = 'Please enter your email (e.g., you@example.com)';
                    inputEl.focus();
                } else if (data.type === 'email_sent') {
                    addMessage('assistant', data.content);
                    isWaitingForEmail = false;
                } else if (data.type === 'error') {
                    hideTypingIndicator();
                    addMessage('assistant', 'Sorry, I encountered an error. Please try again.');
                }
            }

            function addMessage(role, content) {
                const messagesDiv = document.getElementById('chatMessages');
                const messageDiv = document.createElement('div');
                messageDiv.className = `message ${role}`;
                
                const contentDiv = document.createElement('div');
                contentDiv.className = 'message-content';
                contentDiv.textContent = content;
                
                messageDiv.appendChild(contentDiv);
                messagesDiv.appendChild(messageDiv);
                messagesDiv.scrollTop = messagesDiv.scrollHeight;
            }

            function showTypingIndicator() {
                document.getElementById('typingIndicator').style.display = 'flex';
                const messagesDiv = document.getElementById('chatMessages');
                messagesDiv.scrollTop = messagesDiv.scrollHeight;
            }

            function hideTypingIndicator() {
                document.getElementById('typingIndicator').style.display = 'none';
            }

            function sendMessage() {
                const inputEl = document.getElementById('chatInput');
                const value = inputEl.value.trim();
                if (!value) return;

                // If we're awaiting an email, treat the next user message as the email
                if (isWaitingForEmail && conversationId) {
                    const email = value;
                    addMessage('user', email);
                    showTypingIndicator();

                    fetch('/submit-email', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ email, conversation_id: conversationId })
                    })
                    .then(r => r.json())
                    .then(data => {
                        hideTypingIndicator();
                        if (data && data.success) {
                            addMessage('assistant', "Thank you! I've sent you a thank you note. It was great chatting with you!");
                        } else {
                            addMessage('assistant', "Hmm, that didn't look like a valid email. We can continue chatting, or you can share it later.");
                        }
                        isWaitingForEmail = false;
                        inputEl.placeholder = 'Type your message...';
                    })
                    .catch(() => {
                        hideTypingIndicator();
                        addMessage('assistant', 'There was an issue processing your email. Feel free to continue our conversation.');
                        isWaitingForEmail = false;
                        inputEl.placeholder = 'Type your message...';
                    });

                    inputEl.value = '';
                    return;
                }

                // Normal chat message via WebSocket
                if (ws && ws.readyState === WebSocket.OPEN) {
                    addMessage('user', value);
                    showTypingIndicator();
                    ws.send(JSON.stringify({
                        type: 'message',
                        content: value,
                        conversation_id: conversationId
                    }));
                    inputEl.value = '';
                }
            }

            function showEmailModal() {
                document.getElementById('emailModal').style.display = 'block';
            }

            function hideEmailModal() {
                document.getElementById('emailModal').style.display = 'none';
            }

            function submitEmail() {
                const emailInput = document.getElementById('emailInput');
                const email = emailInput.value.trim();
                
                if (email && conversationId) {
                    fetch('/submit-email', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                        },
                        body: JSON.stringify({
                            email: email,
                            conversation_id: conversationId
                        })
                    })
                    .then(response => response.json())
                    .then(data => {
                        if (data.success) {
                            addMessage('assistant', 'Thank you! I\\'ve sent you a thank you note. It was great chatting with you!');
                        } else {
                            addMessage('assistant', 'There was an issue with your email. Let\\'s continue our conversation!');
                        }
                        hideEmailModal();
                        isWaitingForEmail = false;
                    });
                }
            }

            // Event listeners
            document.getElementById('sendButton').addEventListener('click', sendMessage);
            document.getElementById('chatInput').addEventListener('keypress', function(e) {
                if (e.key === 'Enter') {
                    sendMessage();
                }
            });

            document.getElementById('submitEmail').addEventListener('click', submitEmail);
            document.getElementById('skipEmail').addEventListener('click', function() {
                hideEmailModal();
                addMessage('assistant', 'No problem! Feel free to continue asking questions.');
                isWaitingForEmail = false;
            });

            document.getElementById('emailInput').addEventListener('keypress', function(e) {
                if (e.key === 'Enter') {
                    submitEmail();
                }
            });

            // Initialize
            connectWebSocket();
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time chat"""
    await websocket.accept()
    conversation_id = str(uuid.uuid4())
    
    # Initialize conversation
    agent = get_conversation_agent()
    conversation_state = agent.start_conversation()
    active_conversations[conversation_id] = conversation_state
    
    # Send conversation started message
    await websocket.send_text(json.dumps({
        "type": "conversation_started",
        "conversation_id": conversation_id
    }))
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            if message_data["type"] == "message":
                user_message = message_data["content"]
                conv_id = message_data.get("conversation_id", conversation_id)
                
                if conv_id in active_conversations:
                    # Process message through conversation agent
                    state = active_conversations[conv_id]
                    
                    try:
                        # Get fresh agent instance
                        agent = get_conversation_agent()
                        # Process the message
                        # Track how many assistant messages existed before processing
                        prev_assistant_count = len([m for m in state["messages"] if m["role"] == "assistant"])
                        new_state = agent.process_message(state, user_message)
                        active_conversations[conv_id] = new_state
                        
                        # Compute all new assistant messages generated by this turn
                        assistant_messages = [m for m in new_state["messages"] if m["role"] == "assistant"]
                        new_outputs = assistant_messages[prev_assistant_count:]
                        
                        # Send them in order: answer(s) first, then email request if present
                        for idx, msg in enumerate(new_outputs):
                            content = msg.get("content", "")
                            is_last = (idx == len(new_outputs) - 1)
                            is_email_request = (
                                new_state["message_count"] >= settings.conversation_threshold
                                and not new_state["email_collected"]
                                and "email" in content.lower()
                            )
                            payload_type = "email_request" if (is_last and is_email_request) else "message"
                            await websocket.send_text(json.dumps({
                                "type": payload_type,
                                "content": content
                            }))
                        
                    except Exception as e:
                        logger.error(f"Error processing message: {e}")
                        await websocket.send_text(json.dumps({
                            "type": "error",
                            "content": "Sorry, I encountered an error processing your message."
                        }))
                
    except WebSocketDisconnect:
        # Clean up conversation
        if conversation_id in active_conversations:
            del active_conversations[conversation_id]
        logger.info(f"WebSocket disconnected for conversation {conversation_id}")

@app.post("/submit-email")
async def submit_email(email_data: EmailSubmission):
    """Handle email submission"""
    try:
        conversation_id = email_data.conversation_id
        email = str(email_data.email)
        
        if conversation_id not in active_conversations:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        # Update conversation state with email
        state = active_conversations[conversation_id]
        agent = get_conversation_agent()
        updated_state = agent.set_user_email(state, email)
        active_conversations[conversation_id] = updated_state
        
        return {"success": True, "message": "Email submitted successfully"}
        
    except Exception as e:
        logger.error(f"Error submitting email: {e}")
        return {"success": False, "message": "Error processing email"}

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    email_svc = get_email_service()
    return {
        "status": "healthy",
        "conversation_count": len(active_conversations),
        "email_config": email_svc.test_email_configuration()
    }

@app.post("/admin/add-knowledge")
async def add_knowledge(content: str, source: str = "manual"):
    """Admin endpoint to add knowledge to RAG system"""
    try:
        rag = get_rag_system()
        success = rag.add_document(content, {"source": source})
        if success:
            return {"success": True, "message": "Knowledge added successfully"}
        else:
            raise HTTPException(status_code=500, detail="Failed to add knowledge")
    except Exception as e:
        logger.error(f"Error adding knowledge: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/admin/force-refresh")
async def force_refresh_get():
    """Force refresh - completely reload RAG system (GET version for browser)"""
    return await force_refresh()

@app.get("/admin/reload-documents")
async def reload_documents():
    """Reload documents without recreating the vector database"""
    try:
        rag = get_rag_system()

        # Load documents manually and add them
        from pathlib import Path
        from langchain_community.document_loaders import (
            DirectoryLoader,
            TextLoader,
            PyPDFLoader,
        )

        # Check data directory paths - prioritize project root
        possible_paths = [
            Path(__file__).parent.parent / "data",  # Project root data directory
            Path("../data"),  # Relative to src directory
            Path("./data"),  # Current working directory data
        ]

        data_path = None
        for path in possible_paths:
            if path.exists():
                # Check if this path actually has supported files
                md_files = list(path.glob("*.md"))
                txt_files = list(path.glob("*.txt"))
                pdf_files = list(path.glob("*.pdf"))
                if md_files or txt_files or pdf_files:
                    data_path = path
                    logger.info(
                        f"Found data directory at: {path.absolute()} (md={len(md_files)}, txt={len(txt_files)}, pdf={len(pdf_files)})"
                    )
                    break
                else:
                    logger.info(
                        f"Path {path.absolute()} exists but no supported files found"
                    )

        if not data_path:
            return {
                "success": False,
                "message": "Data directory with .md/.txt/.pdf files not found",
            }

        # Load markdown and text files
        documents = []
        try:
            md_loader = DirectoryLoader(
                str(data_path),
                glob="**/*.md",
                loader_cls=TextLoader,
                loader_kwargs={"encoding": "utf-8"},
            )
            documents.extend(md_loader.load())
        except Exception as e:
            logger.warning(f"Error loading markdown files: {e}")

        try:
            txt_loader = DirectoryLoader(
                str(data_path),
                glob="**/*.txt",
                loader_cls=TextLoader,
                loader_kwargs={"encoding": "utf-8"},
            )
            documents.extend(txt_loader.load())
        except Exception as e:
            logger.warning(f"Error loading text files: {e}")

        # Load PDFs page-wise
        try:
            pdf_files = list(Path(data_path).glob("**/*.pdf"))
            for pdf in pdf_files:
                try:
                    loader = PyPDFLoader(str(pdf))
                    documents.extend(loader.load())
                except Exception as pe:
                    logger.warning(f"Error loading PDF {pdf}: {pe}")
        except Exception as e:
            logger.warning(f"Error during PDF aggregation: {e}")

        # Add documents to existing vectorstore
        if documents and rag.vectorstore:
            chunks = rag.text_splitter.split_documents(documents)
            rag.vectorstore.add_documents(chunks)
            rag.vectorstore.persist()

            sources = rag.get_all_sources()
            return {
                "success": True,
                "message": f"Added {len(documents)} documents ({len(chunks)} chunks)",
                "sources": sources,
                "sources_count": len(sources),
            }
        else:
            return {
                "success": False,
                "message": "No documents found or vectorstore not available",
            }

    except Exception as e:
        logger.error(f"Error reloading documents: {e}")
        return {"success": False, "message": f"Error: {str(e)}"}

@app.post("/admin/force-refresh")
async def force_refresh():
    """Force refresh - completely reload RAG system"""
    try:
        # Remove existing vector database directory to avoid stale data
        from pathlib import Path
        from shutil import rmtree
        db_path = Path(settings.vector_db_path)
        if db_path.exists():
            try:
                rmtree(db_path)
                logger.info(f"Removed existing vector DB at {db_path}")
            except Exception as re:
                logger.warning(f"Could not remove vector DB at {db_path}: {re}")
        
        # Get existing RAG system and force reload documents
        rag = get_rag_system()
        rag.force_reload()
        
        sources = rag.get_all_sources()
        
        return {
            "success": True, 
            "message": "RAG system documents reloaded",
            "sources": sources,
            "sources_count": len(sources)
        }
    except Exception as e:
        logger.error(f"Error force refreshing: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/admin/refresh-knowledge")
async def refresh_knowledge():
    """Admin endpoint to refresh RAG knowledge base"""
    try:
        # Reset the global RAG system instance
        global rag_system, conversation_agent
        rag_system = None
        conversation_agent = None
        
        # Get fresh instances (will reinitialize)
        rag = get_rag_system()
        success = rag.refresh_knowledge_base()
        if success:
            return {"success": True, "message": "Knowledge base refreshed"}
        else:
            raise HTTPException(status_code=500, detail="Failed to refresh knowledge base")
    except Exception as e:
        logger.error(f"Error refreshing knowledge: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/admin/test-rag")
async def test_rag(query: str = "What projects have you worked on?"):
    """Test endpoint to check RAG system directly"""
    try:
        rag = get_rag_system()
        result = rag.query(query)
        sources = rag.get_all_sources()
        
        return {
            "query": query,
            "result": result,
            "result_length": len(result),
            "sources": sources,
            "sources_count": len(sources)
        }
    except Exception as e:
        logger.error(f"Error testing RAG: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/admin/knowledge-sources")
async def get_knowledge_sources():
    """Get all knowledge sources in the RAG system"""
    try:
        rag = get_rag_system()
        sources = rag.get_all_sources()
        return {"sources": sources}
    except Exception as e:
        logger.error(f"Error getting knowledge sources: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug
    )
