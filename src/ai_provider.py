"""
AI Provider Factory - Automatically detects and configures the appropriate AI provider
"""

from typing import Optional
import logging
from langchain_openai import ChatOpenAI
from langchain_community.chat_models import ChatGooglePalm

try:
    from langchain_google_genai import ChatGoogleGenerativeAI
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

try:
    from langchain_anthropic import ChatAnthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False

from config.settings import settings

logger = logging.getLogger(__name__)

class AIProviderFactory:
    """Factory class to create appropriate AI provider based on available API keys"""
    
    @staticmethod
    def get_available_providers() -> dict:
        """Get all available AI providers and their status"""
        providers = {
            "openai": {
                "available": bool(settings.openai_api_key),
                "api_key": settings.openai_api_key,
                "models": ["gpt-3.5-turbo", "gpt-4", "gpt-4-turbo-preview"]
            },
            "gemini": {
                "available": GEMINI_AVAILABLE and bool(settings.gemini_api_key),
                "api_key": settings.gemini_api_key,
                "models": ["gemini-pro", "gemini-pro-vision"]
            },
            "anthropic": {
                "available": ANTHROPIC_AVAILABLE and bool(settings.anthropic_api_key),
                "api_key": settings.anthropic_api_key,
                "models": ["claude-3-sonnet-20240229", "claude-3-opus-20240229"]
            }
        }
        return providers
    
    @staticmethod
    def detect_provider() -> str:
        """Auto-detect which AI provider to use based on available API keys"""
        providers = AIProviderFactory.get_available_providers()
        
        # If user specified a provider, try to use it
        if settings.ai_provider and providers.get(settings.ai_provider, {}).get("available"):
            return settings.ai_provider
        
        # Otherwise, find the first available provider
        for provider_name, provider_info in providers.items():
            if provider_info["available"]:
                logger.info(f"Auto-detected AI provider: {provider_name}")
                return provider_name
        
        # If no providers available, return openai as default (will show error later)
        logger.warning("No AI providers available. Please configure an API key.")
        return "openai"
    
    @staticmethod
    def create_llm(provider: Optional[str] = None, model: Optional[str] = None):
        """Create LLM instance based on provider"""
        if provider is None:
            provider = AIProviderFactory.detect_provider()
        
        if model is None:
            model = settings.model_name
        
        try:
            if provider == "openai":
                if not settings.openai_api_key:
                    raise ValueError("OpenAI API key not configured")
                
                model = model or "gpt-3.5-turbo"
                return ChatOpenAI(
                    model=model,
                    temperature=settings.temperature,
                    openai_api_key=settings.openai_api_key
                )
            
            elif provider == "gemini":
                if not GEMINI_AVAILABLE:
                    raise ValueError("langchain-google-genai not installed. Install with: pip install langchain-google-genai")
                if not settings.gemini_api_key:
                    raise ValueError("Gemini API key not configured")
                
                model = model or "gemini-1.5-flash"
                return ChatGoogleGenerativeAI(
                    model=model,
                    temperature=settings.temperature,
                    google_api_key=settings.gemini_api_key
                )
            
            elif provider == "anthropic":
                if not ANTHROPIC_AVAILABLE:
                    raise ValueError("langchain-anthropic not installed. Install with: pip install langchain-anthropic")
                if not settings.anthropic_api_key:
                    raise ValueError("Anthropic API key not configured")
                
                model = model or "claude-3-sonnet-20240229"
                return ChatAnthropic(
                    model=model,
                    temperature=settings.temperature,
                    anthropic_api_key=settings.anthropic_api_key
                )
            
            else:
                raise ValueError(f"Unsupported AI provider: {provider}")
                
        except Exception as e:
            logger.error(f"Error creating LLM for provider {provider}: {e}")
            raise
    
    @staticmethod
    def get_provider_info() -> dict:
        """Get information about the current provider"""
        provider = AIProviderFactory.detect_provider()
        providers = AIProviderFactory.get_available_providers()
        
        return {
            "current_provider": provider,
            "available_providers": [name for name, info in providers.items() if info["available"]],
            "provider_details": providers[provider] if provider in providers else None
        }
