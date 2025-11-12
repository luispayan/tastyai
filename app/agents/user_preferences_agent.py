"""
User Preferences Agent - Extracts and manages user preferences from conversations.
"""

import json
from typing import Dict, Any, List
from app.agents.base_agent import BaseAgent


class UserPreferencesAgent(BaseAgent):
    """
    Agent specialized in extracting and managing user preferences from conversations.
    Focuses on recipe and food-related preferences but can be extended for other domains.
    """
    
    def __init__(self):
        super().__init__(
            name="UserPreferencesAgent", 
            model="gpt-3.5-turbo"
        )
        
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process user preference extraction from conversations and messages.
        
        Args:
            input_data: Dictionary with keys:
                - conversation: List of previous conversation messages
                - new_message: The new message to process
                - current_preferences: List of existing preferences (optional)
                
        Returns:
            Dictionary with updated preferences array
        """
        conversation = input_data.get("conversation", [])
        new_message = input_data.get("new_message", "")
        current_preferences = input_data.get("current_preferences", [])
        language = input_data.get("language", "english")
        
        if not new_message:
            return {"error": "No message provided for preference extraction"}
        
        system_message = self._get_preference_extraction_prompt()
        
        conversation_context = self._format_conversation_context(conversation)
        
        user_prompt = f"""
        Current Preferences: {json.dumps(current_preferences)}
        
        Conversation Context:
        {conversation_context}
        
        New Message to Process: "{new_message}"
        
        Extract all user preferences from the conversation and new message. Return only a JSON array of unique preferences.
        """
        
        response = await self.call_openai(user_prompt, system_message, language)
        
        try:
            extracted_preferences = json.loads(response)
            
            if isinstance(extracted_preferences, list):
                all_preferences = list(set(current_preferences + extracted_preferences))
                
                return {
                    "agent": self.name,
                    "preferences": all_preferences,
                    "new_preferences_found": [p for p in extracted_preferences if p not in current_preferences],
                    "total_preferences_count": len(all_preferences),
                    "status": "success"
                }
            else:
                return {"error": "Invalid response format from AI - expected array"}
                
        except json.JSONDecodeError:
            return {"error": f"Failed to parse AI response as JSON: {response}"}
    
    def _get_preference_extraction_prompt(self) -> str:
        """
        Returns the system prompt template for preference extraction.
        """
        return """You are a user preference extraction specialist. Your job is to analyze conversations and messages to identify user preferences, especially related to recipes, food, dietary restrictions, and cooking preferences.

Look for the following types of preferences:
- Dietary restrictions (vegetarian, vegan, gluten-free, keto, etc.)
- Food allergies (nuts, dairy, shellfish, etc.)
- Cuisine preferences (Italian, Mexican, Asian, etc.)
- Ingredient preferences or dislikes (loves garlic, hates onions, etc.)
- Cooking methods (grilling, baking, quick meals, etc.)
- Meal types (breakfast, lunch, dinner, snacks, etc.)
- Texture preferences (crispy, creamy, spicy, mild, etc.)
- Health goals (low-carb, high-protein, low-sodium, etc.)

IMPORTANT INSTRUCTIONS:
1. Extract preferences from BOTH the conversation history AND the new message
2. Return ONLY a JSON array of strings containing unique preferences
3. Use clear, concise preference descriptions
4. Combine similar preferences (e.g., "vegetarian" and "no meat" should just be "vegetarian")
5. Include both positive preferences (likes) and negative preferences (dislikes/restrictions)
6. Even if the user message is in other languages, respond in English.
7. Do not include explanations or additional text - ONLY the JSON array

Example output format:
["vegetarian", "gluten-free", "loves spicy food", "no nuts", "prefers quick meals", "Italian cuisine"]"""
    
    def _format_conversation_context(self, conversation: List[Dict]) -> str:
        """
        Formats the conversation context for the AI prompt.
        """
        if not conversation:
            return "No previous conversation history."
        
        context_lines = []
        for msg in conversation[-5:]:
            role = msg.get('role', 'user')
            content = msg.get('content', '')
            context_lines.append(f"{role.upper()}: {content}")
        
        return "\n".join(context_lines)
