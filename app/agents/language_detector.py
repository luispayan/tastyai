"""
Language Detection Agent for Multi-language Support
"""

import re
from typing import Dict, Tuple
from app.agents.base_agent import BaseAgent


class LanguageDetector(BaseAgent):
    """
    Agent specialized in detecting the language of user messages and maintaining
    conversation language context for multi-language support.
    """
    
    def __init__(self):
        super().__init__(
            name="LanguageDetector",
            model="gpt-3.5-turbo"
        )
        
        self.language_patterns = {
            'spanish': {
                'keywords': ['hola', 'gracias', 'por favor', 'cómo', 'qué', 'receta', 'cocina', 'comida'],
                'patterns': [r'\b(el|la|los|las)\b', r'\b(sí|no)\b', r'\b(muy|más)\b']
            },
            'french': {
                'keywords': ['bonjour', 'merci', 's\'il vous plaît', 'comment', 'recette', 'cuisine'],
                'patterns': [r'\b(le|la|les)\b', r'\b(oui|non)\b', r'\b(très|plus)\b']
            },
            'german': {
                'keywords': ['hallo', 'danke', 'bitte', 'wie', 'rezept', 'küche', 'essen'],
                'patterns': [r'\b(der|die|das)\b', r'\b(ja|nein)\b', r'\b(sehr|mehr)\b']
            },
            'italian': {
                'keywords': ['ciao', 'grazie', 'per favore', 'come', 'ricetta', 'cucina'],
                'patterns': [r'\b(il|la|gli|le)\b', r'\b(sì|no)\b', r'\b(molto|più)\b']
            },
            'portuguese': {
                'keywords': ['olá', 'obrigado', 'por favor', 'como', 'receita', 'cozinha'],
                'patterns': [r'\b(o|a|os|as)\b', r'\b(sim|não)\b', r'\b(muito|mais)\b']
            }
        }
    
    async def detect_language(self, text: str, conversation_context: list = None) -> Tuple[str, float]:
        """
        Detect the language of the given text.
        
        Args:
            text: Text to analyze for language detection
            conversation_context: Previous messages for context (optional)
            
        Returns:
            Tuple of (language_code, confidence_score)
        """
        if not text or not text.strip():
            return "english", 0.5
        
        text_lower = text.lower()
        
        quick_result = self._quick_language_detection(text_lower)
        if quick_result[1] > 0.7:
            return quick_result
        
        ai_result = await self._ai_language_detection(text, conversation_context)
        
        if ai_result[1] > 0.6:
            return ai_result
        elif quick_result[1] > 0.4:
            return quick_result
        else:
            return "english", 0.5
    
    def _quick_language_detection(self, text_lower: str) -> Tuple[str, float]:
        """
        Quick language detection using keyword patterns.
        
        Args:
            text_lower: Lowercase text to analyze
            
        Returns:
            Tuple of (language_code, confidence_score)
        """
        language_scores = {}
        
        for lang, patterns in self.language_patterns.items():
            score = 0
            total_possible = len(patterns['keywords']) + len(patterns['patterns'])
            
            for keyword in patterns['keywords']:
                if keyword in text_lower:
                    score += 1
            
            for pattern in patterns['patterns']:
                if re.search(pattern, text_lower):
                    score += 1
            
            if total_possible > 0:
                confidence = score / total_possible
                language_scores[lang] = confidence
        
        if language_scores:
            best_lang = max(language_scores, key=language_scores.get)
            best_score = language_scores[best_lang]
            
            if best_score > 0.2:
                return best_lang, best_score
        
        return "english", 0.3
    
    async def _ai_language_detection(self, text: str, context: list = None) -> Tuple[str, float]:
        """
        Use AI to detect language with higher accuracy.
        
        Args:
            text: Text to analyze
            context: Conversation context for better detection
            
        Returns:
            Tuple of (language_code, confidence_score)
        """
        try:
            system_message = """You are a language detection specialist. Analyze the given text and determine its language.

Respond with ONLY a JSON object in this exact format:
{
    "language": "language_name",
    "language_code": "language_code",
    "confidence": 0.0-1.0
}

Supported languages:
- english (en)
- spanish (es) 
- french (fr)
- german (de)
- italian (it)
- portuguese (pt)

If you detect a different language, map it to the closest supported one or default to "english".

Consider the context if provided, but focus primarily on the new text."""
            
            context_text = ""
            if context:
                recent_messages = context[-3:]
                context_lines = []
                for msg in recent_messages:
                    if isinstance(msg, dict):
                        content = msg.get('content', '') or msg.get('message', '')
                        role = msg.get('role', 'user')
                        context_lines.append(f"{role}: {content}")
                context_text = "\n".join(context_lines)
            
            user_prompt = f"""
Text to analyze: "{text}"

{f"Recent conversation context:{chr(10)}{context_text}" if context_text else ""}

Detect the language of the main text."""
            
            response = await self.call_openai(user_prompt, system_message)
            
            import json
            
            start = response.find('{')
            end = response.rfind('}') + 1
            
            if start != -1 and end > start:
                json_str = response[start:end]
                result = json.loads(json_str)
                
                language_code = result.get('language_code', 'english')
                confidence = float(result.get('confidence', 0.5))
                
                language_mapping = {
                    'en': 'english', 'es': 'spanish', 'fr': 'french',
                    'de': 'german', 'it': 'italian', 'pt': 'portuguese'
                }
                
                if language_code in language_mapping:
                    language_code = language_mapping[language_code]
                elif language_code not in language_mapping.values():
                    language_code = 'english'
                
                return language_code, min(1.0, max(0.0, confidence))
            
        except (json.JSONDecodeError, ValueError, KeyError, TypeError):
            # Fallback if AI detection fails
            pass
        
        return "english", 0.4
    
    def get_language_info(self, language_code: str) -> Dict[str, str]:
        """
        Get information about a language code.
        
        Args:
            language_code: The language code to get info for
            
        Returns:
            Dictionary with language information
        """
        language_info = {
            'english': {'name': 'English', 'code': 'en', 'native_name': 'English'},
            'spanish': {'name': 'Spanish', 'code': 'es', 'native_name': 'Español'},
            'french': {'name': 'French', 'code': 'fr', 'native_name': 'Français'},
            'german': {'name': 'German', 'code': 'de', 'native_name': 'Deutsch'},
            'italian': {'name': 'Italian', 'code': 'it', 'native_name': 'Italiano'},
            'portuguese': {'name': 'Portuguese', 'code': 'pt', 'native_name': 'Português'}
        }
        
        return language_info.get(language_code, language_info['english'])
    
    async def process(self, input_data: Dict) -> Dict:
        """
        Process language detection request.
        
        Args:
            input_data: Dictionary with 'text' and optional 'context'
            
        Returns:
            Dictionary with language detection results
        """
        text = input_data.get('text', '')
        context = input_data.get('context', [])
        
        language, confidence = await self.detect_language(text, context)
        language_info = self.get_language_info(language)
        
        return {
            'agent': self.name,
            'detected_language': language,
            'confidence': confidence,
            'language_info': language_info,
            'status': 'success'
        }
