"""
Recipe Options Agent - Presents recipe recommendations in a user-friendly format.
"""

import json
from typing import Dict, Any, List
from app.agents.base_agent import BaseAgent


class RecipeOptionsAgent(BaseAgent):
    """
    Agent specialized in taking recipe search results and presenting them
    to users in an engaging, formatted message with clear options.
    """
    
    def __init__(self):
        super().__init__(
            name="RecipeOptionsAgent",
            model="gpt-3.5-turbo"
        )
        
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process recipe results and generate a user-friendly presentation message.
        
        Args:
            input_data: Dictionary with keys:
                - recipes: List of recipe dictionaries from recipes_finder_agent
                - user_query: Original user query (optional)
                - preferences: User preferences context (optional)
                - style: Presentation style ('detailed', 'brief', 'casual') (optional)
                
        Returns:
            Dictionary with formatted message and metadata
        """
        recipes = input_data.get("recipes", [])
        user_query = input_data.get("user_query", "")
        preferences = input_data.get("preferences", [])
        style = input_data.get("style", "detailed")
        language = input_data.get("language", "english")
        
        if not recipes:
            no_results_message = self._get_no_results_message(language)
            return {
                "agent": self.name,
                "message": no_results_message,
                "recipes_count": 0,
                "status": "no_results"
            }
        
        try:
            formatted_message = await self._generate_presentation_message(
                recipes, user_query, preferences, style, language
            )
            
            summary = self._create_recipe_summary(recipes)
            
            return {
                "agent": self.name,
                "message": formatted_message,
                "recipes_count": len(recipes),
                "recipe_summary": summary,
                "style": style,
                "status": "success"
            }
            
        except (ValueError, KeyError, TypeError) as e:
            return {
                "agent": self.name,
                "error": f"Error generating recipe presentation: {str(e)}",
                "status": "error"
            }
    
    async def _generate_presentation_message(self, recipes: List[Dict], user_query: str, preferences: List[str], style: str, language: str = "english") -> str:
        """
        Use AI to generate a natural, engaging presentation of the recipe options.
        """
        system_message = self._get_presentation_prompt(style)
        
        recipes_data = []
        for i, recipe in enumerate(recipes[:3], 1):
            recipe_info = {
                "rank": i,
                "title": recipe.get("title", "Untitled Recipe"),
                "source": recipe.get("source", "Unknown"),
                "description": recipe.get("description", "No description available"),
                "link": recipe.get("link", ""),
                "similarity_score": recipe.get("similarity_score", 0)
            }
            recipes_data.append(recipe_info)
        
        user_prompt = f"""
        User Query: "{user_query}"
        User Preferences: {preferences}
        
        Recipe Options Found:
        {json.dumps(recipes_data, indent=2)}
        
        Create an engaging message presenting these recipe options to the user.
        """
        
        response = await self.call_openai(user_prompt, system_message, language)
        return response
    
    def _get_presentation_prompt(self, style: str) -> str:
        """
        Returns the system prompt for recipe presentation based on style.
        """
        base_prompt = (
            "You are a friendly recipe assistant that presents recipe options to users in an engaging way.\n"
            "\n"
            "Your job is to:\n"
            "1. Create a warm, helpful message that presents the recipe options\n"
            "2. Acknowledge the user's request\n"
            "3. Present each recipe clearly with key details\n"
            "4. Include why each recipe might be a good match\n"
            "5. Encourage the user to explore the options\n"
            "6. Be conversational and enthusiastic about food\n"
            "\n"
            "IMPORTANT FORMATTING RULES:\n"
            "- Use clear structure with headings or numbers for each recipe\n"
            "- Include the recipe title, source, and brief description\n"
            "- Mention why each recipe matches their request\n"
            "- Keep descriptions concise but appetizing\n"
            "- End with an encouraging call to action\n"
            "- Use emojis sparingly but appropriately\n"
        )
        
        if style == "brief":
            return base_prompt + "\nStyle: Keep the message concise and to-the-point. Focus on essential details only."
        elif style == "casual":
            return base_prompt + "\nStyle: Use a very friendly, casual tone as if talking to a friend. Include more personality and enthusiasm."
        else:
            return base_prompt + "\nStyle: Provide detailed descriptions and explanations. Include helpful context about ingredients or cooking methods."
    
    def _create_recipe_summary(self, recipes: List[Dict]) -> List[Dict]:
        """
        Create a structured summary of the recipes for further processing.
        """
        summary = []
        for recipe in recipes[:3]:
            summary_item = {
                "title": recipe.get("title", "Untitled Recipe"),
                "source": recipe.get("source", "Unknown"),
                "link": recipe.get("link", ""),
                "rank": recipe.get("rank", 0),
                "similarity_score": recipe.get("similarity_score", 0),
                "has_link": bool(recipe.get("link"))
            }
            summary.append(summary_item)
        
        return summary
    
    def _get_no_results_message(self, language: str) -> str:
        """
        Get no results message in the appropriate language.
        
        Args:
            language: Target language
            
        Returns:
            Translated no results message
        """
        messages = {
            "english": "I couldn't find any recipes matching your request. Could you try with different ingredients or keywords?",
            "spanish": "No pude encontrar recetas que coincidan con tu solicitud. ¿Podrías intentar con diferentes ingredientes o palabras clave?",
            "french": "Je n'ai pas trouvé de recettes correspondant à votre demande. Pourriez-vous essayer avec des ingrédients ou des mots-clés différents?",
            "german": "Ich konnte keine Rezepte finden, die Ihrer Anfrage entsprechen. Könnten Sie es mit verschiedenen Zutaten oder Stichwörtern versuchen?",
            "italian": "Non sono riuscito a trovare ricette che corrispondano alla tua richiesta. Potresti provare con ingredienti o parole chiave diverse?",
            "portuguese": "Não consegui encontrar receitas que correspondam à sua solicitação. Você poderia tentar com ingredientes ou palavras-chave diferentes?"
        }
        
        return messages.get(language, messages["english"])
