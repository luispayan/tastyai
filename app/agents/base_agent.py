"""
Base Agent class for all AI agents in the system.
"""

import os
import asyncio
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import torch
import openai
from dotenv import load_dotenv

load_dotenv()

class BaseAgent(ABC):
    """
    Abstract base class for all AI agents.
    Provides common functionality like OpenAI integration and PyTorch support.
    """
    
    def __init__(self, name: str, model: str = "gpt-3.5-turbo"):
        self.name = name
        self.model = model
        openai.api_key = os.getenv("OPENAI_API_KEY")
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
    async def call_openai(self, prompt: str, system_message: Optional[str] = None, language: str = "english") -> str:
        """
        Make an async call to OpenAI API with language support.
        
        Args:
            prompt: The user prompt
            system_message: Optional system message to set context
            language: Language for the response (default "english")
            
        Returns:
            The AI response as a string
        """
        try:
            messages = []
            language_instruction = self._get_language_instruction(language)
            
            if system_message:
                enhanced_system_message = f"{system_message}\n\n{language_instruction}"
                messages.append({"role": "system", "content": enhanced_system_message})
            else:
                messages.append({"role": "system", "content": language_instruction})
            
            messages.append({"role": "user", "content": prompt})
            
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=messages,
                temperature=0.7
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            return f"Error calling OpenAI: {str(e)}"
    
    def _get_language_instruction(self, language: str) -> str:
        """
        Get language-specific instructions for the AI response.
        
        Args:
            language: Target language for the response
            
        Returns:
            Language instruction string
        """
        language_instructions = {
            "english": "Respond in English.",
            "spanish": "Responde en español. Utiliza un lenguaje natural y apropiado.",
            "french": "Répondez en français. Utilisez un langage naturel et approprié.",
            "german": "Antworten Sie auf Deutsch. Verwenden Sie natürliche und angemessene Sprache.",
            "italian": "Rispondi in italiano. Usa un linguaggio naturale e appropriato.",
            "portuguese": "Responda em português. Use linguagem natural e apropriada."
        }
        
        return language_instructions.get(language, "Respond in English.")
    
    @abstractmethod
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process input data and return result.
        This method must be implemented by all concrete agents.
        
        Args:
            input_data: Dictionary containing input parameters
            
        Returns:
            Dictionary containing the processed result
        """
        pass
    
    def get_info(self) -> Dict[str, str]:
        """
        Get basic information about the agent.
        
        Returns:
            Dictionary with agent information
        """
        return {
            "name": self.name,
            "model": self.model,
            "device": str(self.device),
            "type": self.__class__.__name__
        }
