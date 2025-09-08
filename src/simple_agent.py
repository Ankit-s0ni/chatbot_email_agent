from typing import TypedDict, List, Optional
import logging
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.rag_system import RAGSystem
from src.email_service import EmailService
from src.ai_provider import AIProviderFactory
from config.settings import settings

logger = logging.getLogger(__name__)

class ConversationState(TypedDict):
    """State for the conversation flow"""
    messages: List[dict]
    message_count: int
    email_collected: bool
    user_email: Optional[str]
    rag_context: Optional[str]

class SimpleConversationAgent:
    """Simple conversation agent without LangGraph for easier setup"""
    
    def __init__(self):
        # Create LLM using the flexible AI provider
        try:
            self.llm = AIProviderFactory.create_llm()
            provider_info = AIProviderFactory.get_provider_info()
            logger.info(f"Using AI provider: {provider_info['current_provider']}")
        except Exception as e:
            logger.error(f"Failed to initialize AI provider: {e}")
            raise
        
        self.rag_system = RAGSystem()
        self.email_service = EmailService()
    
    def start_conversation(self) -> ConversationState:
        """Initialize a new conversation"""
        return {
            "messages": [{
                "role": "assistant",
                "content": "Hi! I'm here to help you learn more about this portfolio. What would you like to know?"
            }],
            "message_count": 0,
            "email_collected": False,
            "user_email": None,
            "rag_context": None
        }
    
    def process_message(self, state: ConversationState, user_message: str) -> ConversationState:
        """Process a user message and return updated state"""
        # Get relevant context from RAG system
        rag_context = self.rag_system.query(user_message)
        
        # Debug logging
        logger.info(f"User query: '{user_message}'")
        logger.info(f"RAG context length: {len(rag_context)} characters")
        logger.info(f"RAG context preview: {rag_context[:200]}...")
        
        # Create system prompt with RAG context
        system_prompt = f"""You are a helpful AI assistant for a personal portfolio website. 
        You have access to detailed information about the portfolio owner.
        
        Relevant context about the portfolio owner:
        {rag_context}
        
        Instructions:
        - Be conversational and engaging
        - Use the provided context to answer questions accurately
        - If you don't know something, say so rather than making things up
        - Keep responses concise but informative
        - Be professional but friendly
        """
        
        # Prepare conversation history
        conversation_history = ""
        for msg in state["messages"]:
            role = "Human" if msg["role"] == "user" else "Assistant"
            conversation_history += f"{role}: {msg['content']}\n"
        
        # Add current user message
        conversation_history += f"Human: {user_message}\n"
        
        # Create the full prompt
        full_prompt = f"{system_prompt}\n\nConversation:\n{conversation_history}\nAssistant:"
        
        try:
            # Get LLM response
            response = self.llm.invoke(full_prompt)
            
            # Extract content based on response type
            if hasattr(response, 'content'):
                assistant_response = response.content
            else:
                assistant_response = str(response)
            
            # Check if we should ask for email after this exchange
            # We need to check against the incremented count
            should_ask_email = (
                not state["email_collected"] and 
                state["message_count"] + 1 >= settings.conversation_threshold and
                state["message_count"] + 1 < settings.max_conversation_length
            )
            
            # Update state with separate assistant message for email ask (if needed)
            new_state = state.copy()
            new_state["messages"].extend([
                {"role": "user", "content": user_message},
                {"role": "assistant", "content": assistant_response}
            ])
            new_state["message_count"] = state["message_count"] + 1
            new_state["rag_context"] = rag_context

            # Ask for email as a separate assistant message (not combined with the answer)
            if should_ask_email:
                new_state = self.ask_for_email(new_state)
            
            return new_state
            
        except Exception as e:
            logger.error(f"Error processing message: {e}")
            # Return error state
            new_state = state.copy()
            new_state["messages"].extend([
                {"role": "user", "content": user_message},
                {"role": "assistant", "content": "I'm sorry, I encountered an error processing your message. Please try again."}
            ])
            new_state["message_count"] = state["message_count"] + 1
            return new_state
    
    def should_ask_for_email(self, state: ConversationState) -> bool:
        """Check if we should ask for email"""
        return (
            not state["email_collected"] and 
            state["message_count"] >= settings.conversation_threshold and
            state["message_count"] < settings.max_conversation_length
        )
    
    def ask_for_email(self, state: ConversationState) -> ConversationState:
        """Ask for user's email address"""
        email_request = "I've really enjoyed our conversation! I'd love to stay in touch and send you a quick thank you note. Would you mind sharing your email address with me?"
        
        new_state = state.copy()
        new_state["messages"].append({
            "role": "assistant", 
            "content": email_request
        })
        
        return new_state
    
    def set_user_email(self, state: ConversationState, email: str) -> ConversationState:
        """Set user email and send thank you"""
        new_state = state.copy()
        new_state["user_email"] = email
        
        try:
            # Send thank you email
            success = self.email_service.send_thank_you_email(email, state["messages"])
            
            if success:
                new_state["messages"].append({
                    "role": "assistant",
                    "content": "Thank you! I've sent you a thank you note. It was great chatting with you!"
                })
                new_state["email_collected"] = True
            else:
                new_state["messages"].append({
                    "role": "assistant",
                    "content": "Thank you for sharing your email! There was an issue sending the thank you note, but I appreciate our conversation!"
                })
                
        except Exception as e:
            logger.error(f"Failed to send thank you email: {e}")
            new_state["messages"].append({
                "role": "assistant",
                "content": "Thank you for sharing your email! I'll make sure to follow up soon."
            })
        
        return new_state

# Use the simple agent as ConversationAgent for compatibility
ConversationAgent = SimpleConversationAgent
