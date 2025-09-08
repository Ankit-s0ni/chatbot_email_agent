#!/usr/bin/env python3
"""
Startup script for the Smart Portfolio Assistant
"""

import os
import sys
import logging
from pathlib import Path

# Add src to path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

def setup_logging():
    """Configure logging"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('app.log'),
            logging.StreamHandler(sys.stdout)
        ]
    )

def check_environment():
    """Check if required environment variables are set"""
    # Load environment variables
    from dotenv import load_dotenv
    load_dotenv()
    
    ai_provider = os.getenv('AI_PROVIDER', 'gemini').lower()
    
    # Required variables for AI provider
    required_vars = []
    
    # Add AI provider specific API key
    if ai_provider == 'openai':
        required_vars.append('OPENAI_API_KEY')
    elif ai_provider == 'gemini':
        required_vars.append('GEMINI_API_KEY')
    elif ai_provider == 'anthropic':
        required_vars.append('ANTHROPIC_API_KEY')
    
    missing_vars = []
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        print("❌ Missing required environment variables:")
        for var in missing_vars:
            print(f"   - {var}")
        print(f"\nCurrent AI provider: {ai_provider}")
        print("Please edit your .env file and add the required API key.")
        return False
    
    # Check email configuration (optional)
    email_configured = bool(os.getenv('FROM_EMAIL') and os.getenv('FROM_NAME'))
    
    print(f"✅ Environment variables configured for {ai_provider}")
    if not email_configured:
        print("⚠️  Email not configured - email features will be disabled")
    
    return True

def initialize_rag_system():
    """Initialize the RAG system with existing data"""
    try:
        from rag_system import RAGSystem
        
        print("🔄 Initializing RAG system...")
        rag = RAGSystem()
        
        sources = rag.get_all_sources()
        if sources:
            print(f"✅ RAG system initialized with {len(sources)} knowledge sources")
        else:
            print("⚠️  RAG system initialized but no knowledge sources found")
            print("   Add your portfolio data to the 'data/' folder and restart")
        
        return True
    except Exception as e:
        print(f"❌ Error initializing RAG system: {e}")
        return False

def test_email_service():
    """Test email service configuration"""
    try:
        from email_service import EmailService
        
        email_service = EmailService()
        config_status = email_service.test_email_configuration()
        
        if config_status["sendgrid_configured"] or config_status["smtp_configured"]:
            print("✅ Email service configured")
        else:
            print("⚠️  Email service not fully configured")
            print("   Configure SendGrid or SMTP settings in .env file")
        
        return True
    except Exception as e:
        print(f"❌ Error testing email service: {e}")
        return False

def main():
    """Main startup function"""
    print("🚀 Starting Smart Portfolio Assistant...")
    print("=" * 50)
    
    # Setup logging
    setup_logging()
    
    # Check environment
    if not check_environment():
        sys.exit(1)
    
    # Initialize systems
    if not initialize_rag_system():
        print("⚠️  Continuing with limited RAG functionality...")
    
    if not test_email_service():
        print("⚠️  Continuing with limited email functionality...")
    
    # Start the application
    try:
        print("\n🌟 All systems ready!")
        print("🔗 Starting web server...")
        
        from main import app
        import uvicorn
        from config.settings import settings
        
        print(f"🌍 Server will be available at: http://{settings.host}:{settings.port}")
        print("💬 Open the URL in your browser to start chatting!")
        print("\nPress Ctrl+C to stop the server")
        print("=" * 50)
        
        uvicorn.run(
            app,
            host=settings.host,
            port=settings.port,
            reload=settings.debug,
            log_level="info"
        )
        
    except KeyboardInterrupt:
        print("\n👋 Shutting down gracefully...")
    except Exception as e:
        print(f"❌ Error starting server: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
