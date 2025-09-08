from typing import TypedDict, List, Optional
import logging
import sys
from pathlib import Path

# Try different LangGraph imports
try:
    from langgraph.graph import StateGraph, END
except ImportError:
    try:
        from langgraph import StateGraph, END
    except ImportError:
        print("Warning: LangGraph not properly installed. Using simple conversation flow.")
        StateGraph = None
        END = None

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
    current_query: str

class ConversationAgent:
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
        self.graph = self._create_graph()
    
    def _create_graph(self) -> StateGraph:
        """Create the LangGraph conversation flow"""
        workflow = StateGraph(ConversationState)
        
        # Add nodes
        workflow.add_node("chat", self._chat_node)
        workflow.add_node("check_threshold", self._check_threshold_node)
        workflow.add_node("ask_email", self._ask_email_node)
        workflow.add_node("process_email", self._process_email_node)
        workflow.add_node("send_thanks", self._send_thanks_node)
        
        # Set entry point
        workflow.set_entry_point("chat")
        
        # Add edges
        workflow.add_edge("chat", "check_threshold")
        workflow.add_conditional_edges(
            "check_threshold",
            self._should_ask_email,
            {
                "ask_email": "ask_email",
                "continue_chat": "chat",
                "end": END
            }
        )
        workflow.add_edge("ask_email", "process_email")
        workflow.add_conditional_edges(
            "process_email",
            self._email_provided,
            {
                "send_thanks": "send_thanks",
                "continue": "chat"
            }
        )
        workflow.add_edge("send_thanks", END)
        
        return workflow.compile()
    
    def _chat_node(self, state: ConversationState) -> ConversationState:
        """Main chat node using RAG for responses"""
        current_query = state["current_query"]
        
        # Get relevant context from RAG system
        rag_context = self.rag_system.query(current_query)
        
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
        
        # Prepare messages for LLM
        messages = [{"role": "system", "content": system_prompt}]
        
        # Add conversation history
        for msg in state["messages"]:
            messages.append(msg)
        
        # Add current query
        messages.append({"role": "user", "content": current_query})
        
        # Get LLM response
        messages_for_llm = []
        for msg in messages[1:]:  # Skip system message
            if msg["role"] == "user":
                messages_for_llm.append({"role": "user", "content": msg["content"]})
            else:
                messages_for_llm.append({"role": "assistant", "content": msg["content"]})
        
        # Add system message at the beginning
        full_messages = [{"role": "system", "content": system_prompt}] + messages_for_llm
        
        response = self.llm.invoke(full_messages)
        
        # Update state
        new_state = state.copy()
        new_state["messages"].extend([
            {"role": "user", "content": current_query},
            {"role": "assistant", "content": response.content}
        ])
        new_state["message_count"] = state["message_count"] + 1
        new_state["rag_context"] = rag_context
        
        return new_state
    
    def _check_threshold_node(self, state: ConversationState) -> ConversationState:
        """Check if we should ask for email"""
        return state
    
    def _should_ask_email(self, state: ConversationState) -> str:
        """Conditional logic for email asking"""
        if state["email_collected"]:
            return "end"
        elif state["message_count"] >= settings.conversation_threshold:
            return "ask_email"
        elif state["message_count"] >= settings.max_conversation_length:
            return "end"
        else:
            return "continue_chat"
    
    def _ask_email_node(self, state: ConversationState) -> ConversationState:
        """Ask for user's email address"""
        email_request = """I've really enjoyed our conversation! I'd love to stay in touch and send you a quick thank you note. Would you mind sharing your email address with me?"""
        
        new_state = state.copy()
        new_state["messages"].append({
            "role": "assistant", 
            "content": email_request
        })
        
        return new_state
    
    def _process_email_node(self, state: ConversationState) -> ConversationState:
        """Process the provided email"""
        # This will be handled by the web interface
        return state
    
    def _email_provided(self, state: ConversationState) -> str:
        """Check if email was provided"""
        if state.get("user_email"):
            return "send_thanks"
        else:
            return "continue"
    
    def _send_thanks_node(self, state: ConversationState) -> ConversationState:
        """Send thank you email"""
        if state.get("user_email"):
            try:
                self.email_service.send_thank_you_email(
                    state["user_email"],
                    state["messages"]
                )
                
                new_state = state.copy()
                new_state["messages"].append({
                    "role": "assistant",
                    "content": "Thank you! I've sent you a thank you note. It was great chatting with you!"
                })
                new_state["email_collected"] = True
                
                return new_state
            except Exception as e:
                logger.error(f"Failed to send thank you email: {e}")
                
        return state
    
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
            "rag_context": None,
            "current_query": ""
        }
    
    def process_message(self, state: ConversationState, user_message: str) -> ConversationState:
        """Process a user message through the graph"""
        # Update state with current query
        state["current_query"] = user_message
        
        # Run through the graph
        result = self.graph.invoke(state)
        return result
    
    def set_user_email(self, state: ConversationState, email: str) -> ConversationState:
        """Set user email and process thank you flow"""
        new_state = state.copy()
        new_state["user_email"] = email
        
        # Run through the send thanks node
        return self._send_thanks_node(new_state)
