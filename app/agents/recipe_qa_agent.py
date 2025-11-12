"""
Recipe Q&A Agent - Answers questions about presented recipe options.
"""

from typing import Dict, Any, List
from app.agents.base_agent import BaseAgent


class RecipeQAAgent(BaseAgent):
    """
    Agent specialized in answering questions about currently presented recipes.
    Handles comparisons, details, modifications, and other recipe-related queries.
    """
    
    def __init__(self):
        super().__init__(
            name="RecipeQAAgent",
            model="gpt-3.5-turbo"
        )
        
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process recipe Q&A requests.
        
        Args:
            input_data: Dictionary with keys:
                - user_question: The user's question about recipes
                - presented_recipes: List of recipes currently presented to user
                - question_type: Type of question (comparison, details, modifications, etc.)
                - conversation_context: Recent conversation messages (optional)
                - language: Language for the response (default "english")
                
        Returns:
            Dictionary with Q&A response
        """
        user_question = input_data.get("user_question", "")
        presented_recipes = input_data.get("presented_recipes", [])
        question_type = input_data.get("question_type", "general")
        conversation_context = input_data.get("conversation_context", [])
        language = input_data.get("language", "english")
        
        if not user_question.strip():
            return {
                "agent": self.name,
                "error": "No question provided",
                "status": "error"
            }
        
        if not presented_recipes:
            return {
                "agent": self.name,
                "message": self._get_no_recipes_message(language),
                "status": "no_recipes"
            }

        try:
            response_message = await self._generate_qa_response(
                user_question, presented_recipes, question_type, conversation_context, language
            )
            
            return {
                "agent": self.name,
                "message": response_message,
                "question_type": question_type,
                "recipes_count": len(presented_recipes),
                "status": "success"
            }
            
        except (ValueError, KeyError, TypeError) as e:
            return {
                "agent": self.name,
                "error": f"Error generating Q&A response: {str(e)}",
                "status": "error"
            }
    
    async def _generate_qa_response(
        self, 
        question: str, 
        recipes: List[Dict], 
        question_type: str,
        context: List[Dict],
        language: str
    ) -> str:
        """
        Generate a comprehensive answer to the user's recipe question.
        
        Args:
            question: User's question
            recipes: List of presented recipes
            question_type: Type of question being asked
            context: Conversation context
            language: Target language for response
            
        Returns:
            Detailed response to the user's question
        """
        system_message = self._get_qa_system_prompt(question_type)
        
        recipes_info = self._format_recipes_for_qa(recipes)
        
        context_text = ""
        if context:
            context_lines = []
            for msg in context[-3:]:
                role = msg.get("role", "user") 
                content = msg.get("content", "")
                context_lines.append(f"{role}: {content}")
            context_text = "\n".join(context_lines)
        
        user_prompt = f"""
        CURRENT RECIPE OPTIONS:
        {recipes_info}
        
        CONVERSATION CONTEXT:
        {context_text if context_text else "No previous context"}
        
        USER'S QUESTION:
        "{question}"
        
        QUESTION TYPE: {question_type}
        
        Please provide a helpful, detailed answer to the user's question about these recipes.
        """
        
        response = await self.call_openai(user_prompt, system_message, language)
        return response
    
    def _get_qa_system_prompt(self, question_type: str) -> str:
        """
        Get system prompt based on question type.
        
        Args:
            question_type: The type of question being asked
            
        Returns:
            Appropriate system prompt
        """
        base_prompt = (
            "You are a helpful recipe assistant answering questions about presented recipe options. "
            "Provide accurate, detailed, and friendly responses based on the recipe information provided.\n\n"
        )
        
        type_specific_prompts = {
            "comparison": (
                "Focus on comparing the recipes across the requested dimensions (time, difficulty, "
                "nutrition, ingredients, etc.). Highlight similarities and differences clearly."
            ),
            "details": (
                "Provide specific details about the recipes mentioned. Include ingredients, "
                "cooking methods, nutritional information, and any other relevant specifics."
            ),
            "modifications": (
                "Suggest practical modifications or substitutions for the recipes. Consider dietary "
                "restrictions, ingredient availability, and cooking preferences."
            ),
            "nutrition": (
                "Focus on nutritional aspects of the recipes. Compare calories, macronutrients, "
                "vitamins, and health benefits where possible."
            ),
            "preparation": (
                "Explain cooking methods, preparation steps, timing, and difficulty levels. "
                "Provide practical cooking advice and tips."
            )
        }
        
        specific_prompt = type_specific_prompts.get(question_type, 
            "Answer the question comprehensively based on the available recipe information.")
        
        return base_prompt + specific_prompt + (
            "\n\nFormat your response to be conversational and engaging. "
            "If you don't have specific information to answer the question, "
            "acknowledge this and provide general guidance where appropriate. "
            "\n\nIMPORTANT: If only basic recipe titles are available (without detailed ingredients/instructions), "
            "explain that you need more detailed recipe information to provide a complete answer. "
            "Suggest that the user can ask for the full recipe details first, or provide general guidance based on the recipe names."
        )
    
    def _format_recipes_for_qa(self, recipes: List[Dict]) -> str:
        """
        Format recipe information for Q&A analysis.
        
        Args:
            recipes: List of recipe dictionaries
            
        Returns:
            Formatted string with recipe details
        """
        if not recipes:
            return "No recipes available"
        
        formatted_recipes = []
        has_detailed_info = False
        
        for i, recipe in enumerate(recipes, 1):
            recipe_text = f"Recipe {i}: {recipe.get('title', 'Untitled')}\n"
            
            recipe_keys = set(recipe.keys())
            basic_keys = {'title', 'rank'}
            
            if recipe_keys.issubset(basic_keys) or len(recipe_keys - basic_keys) == 0:
                recipe_text += "  (Limited information available - only title extracted from conversation)\n"
            else:
                has_detailed_info = True
                
                if recipe.get('description'):
                    recipe_text += f"  Description: {recipe['description']}\n"
                
                if recipe.get('ingredients'):
                    ingredients = recipe['ingredients']
                    if isinstance(ingredients, list):
                        recipe_text += f"  Ingredients: {', '.join(ingredients[:5])}...\n"
                    else:
                        recipe_text += f"  Ingredients: {str(ingredients)[:200]}...\n"
                
                if recipe.get('directions'):
                    directions = recipe['directions'] 
                    if isinstance(directions, list):
                        recipe_text += f"  Instructions: {' '.join(directions[:3])}...\n"
                    else:
                        recipe_text += f"  Instructions: {str(directions)[:200]}...\n"
                
                if recipe.get('nutrition'):
                    recipe_text += f"  Nutrition: {recipe['nutrition']}\n"
                
                if recipe.get('prep_time'):
                    recipe_text += f"  Prep Time: {recipe['prep_time']}\n"
                
                if recipe.get('cook_time'):
                    recipe_text += f"  Cook Time: {recipe['cook_time']}\n"
                
                if recipe.get('source'):
                    recipe_text += f"  Source: {recipe['source']}\n"
            
            formatted_recipes.append(recipe_text)
        
        result = "\n".join(formatted_recipes)
        
        if not has_detailed_info:
            result += "\n\nNOTE: Only basic recipe titles are available. Detailed recipe information (ingredients, instructions, etc.) is not currently accessible."
        
        return result
    
    def _get_no_recipes_message(self, language: str) -> str:
        """
        Get "no recipes available" message in appropriate language.
        
        Args:
            language: Target language
            
        Returns:
            Translated message
        """
        messages = {
            "english": "I don't have any recipes to answer questions about right now. Please search for recipes first!",
            "spanish": "No tengo recetas sobre las cuales responder preguntas ahora mismo. ¡Por favor busca recetas primero!",
            "french": "Je n'ai pas de recettes sur lesquelles répondre aux questions pour le moment. Veuillez d'abord rechercher des recettes!",
            "german": "Ich habe derzeit keine Rezepte, über die ich Fragen beantworten könnte. Bitte suchen Sie zuerst nach Rezepten!",
            "italian": "Non ho ricette su cui rispondere alle domande in questo momento. Per favore cerca prima delle ricette!",
            "portuguese": "Não tenho receitas para responder perguntas agora. Por favor, procure receitas primeiro!"
        }
        
        return messages.get(language, messages["english"])
