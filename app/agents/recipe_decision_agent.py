"""
Recipe Decision Agent - Determines if user has made a final recipe choice.
"""

from typing import Dict, Any
from app.agents.base_agent import BaseAgent
from app.database.database_manager import DatabaseManager


class RecipeDecisionAgent(BaseAgent):
    """
    Agent specialized in determining whether a user has made a final decision
    on which recipe to choose from the presented options. Returns a simple
    boolean flag indicating the decision status.
    """
    
    def __init__(self):
        super().__init__(
            name="RecipeDecisionAgent",
            model="gpt-3.5-turbo"
        )
        self.db_manager = DatabaseManager()
        
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process user input to determine if they have made a final recipe decision.
        
        Args:
            input_data: Dictionary with keys:
                - user_message: The user's response/message
                - presented_recipes: List of recipes that were presented to the user (optional)
                - conversation_context: Recent conversation context (optional)
                - conversation_id: The conversation ID for adding messages (optional)
                
        Returns:
            Dictionary with decision status and metadata
        """
        user_message = input_data.get("user_message", "")
        presented_recipes = input_data.get("presented_recipes", [])
        conversation_context = input_data.get("conversation_context", [])
        conversation_id = input_data.get("conversation_id")
        language = input_data.get("language", "english")
        
        if not user_message.strip():
            return {
                "agent": self.name,
                "has_decided": False,
                "confidence": 0.0,
                "reason": "Empty or no user message provided",
                "status": "error"
            }
        
        try:
            # Use AI to determine if user has made a decision or is asking about recipes
            decision_analysis = await self._analyze_user_decision(
                user_message, presented_recipes, conversation_context, language
            )
            
            result = {
                "agent": self.name,
                "has_decided": decision_analysis["has_decided"],
                "is_asking_question": decision_analysis.get("is_asking_question", False),
                "confidence": decision_analysis["confidence"],
                "reason": decision_analysis["reason"],
                "selected_recipe": decision_analysis.get("selected_recipe"),
                "question_type": decision_analysis.get("question_type"),
                "status": "success"
            }
            
            # If user has decided and we have conversation_id, generate detailed recipe message
            if (decision_analysis["has_decided"] and 
                conversation_id and 
                decision_analysis.get("selected_recipe") and
                presented_recipes):
                
                detailed_message = await self._generate_detailed_recipe_message(
                    decision_analysis["selected_recipe"],
                    presented_recipes,
                    user_message,
                    language
                )
                
                if detailed_message:
                    # Add the detailed AI message to the conversation
                    try:
                        created_message = self.db_manager.add_message(
                            conversation_id=conversation_id,
                            sender="assistant",
                            message=detailed_message
                        )
                        result["generated_message"] = {
                            "message_id": created_message.message_id,
                            "content": detailed_message,
                            "status": "added_to_conversation"
                        }
                    except (ValueError, TypeError, AttributeError) as e:
                        result["generated_message"] = {
                            "content": detailed_message,
                            "status": f"error_adding_to_conversation: {str(e)}"
                        }
            
            return result
            
        except (ValueError, KeyError, TypeError) as e:
            return {
                "agent": self.name,
                "has_decided": False,
                "confidence": 0.0,
                "reason": f"Error analyzing decision: {str(e)}",
                "status": "error"
            }
    
    async def _analyze_user_decision(self, user_message: str, recipes: list, context: list, language: str = "english") -> Dict[str, Any]:
        """
        Use AI to analyze if the user has made a final recipe decision.
        
        Args:
            user_message: The user's message to analyze
            recipes: List of presented recipes
            context: Conversation context
            
        Returns:
            Dictionary with decision analysis results
        """
        system_message = self._get_decision_analysis_prompt()
        
        # Prepare recipe titles for reference
        recipe_titles = []
        if recipes:
            for i, recipe in enumerate(recipes[:5], 1):  # Max 5 recipes
                title = recipe.get("title", f"Recipe {i}")
                recipe_titles.append(f"{i}. {title}")
        
        # Format conversation context
        context_text = ""
        if context:
            context_lines = []
            for msg in context[-3:]:  # Last 3 messages for context
                role = msg.get("role", "user")
                content = msg.get("content", "")
                context_lines.append(f"{role}: {content}")
            context_text = "\n".join(context_lines)
        
        user_prompt = f"""
        RECIPE OPTIONS PRESENTED TO USER:
        {chr(10).join(recipe_titles) if recipe_titles else "No specific recipes listed"}
        
        RECENT CONVERSATION CONTEXT:
        {context_text if context_text else "No previous context"}
        
        USER'S LATEST MESSAGE:
        "{user_message}"
        
        Analyze whether the user has made a FINAL DECISION on which recipe to choose.
        """
        
        response = await self.call_openai(user_prompt, system_message, language)
        
        return self._parse_decision_response(response)
    
    def _get_decision_analysis_prompt(self) -> str:
        """
        Returns the system prompt for decision analysis.
        """
        return """You are a decision analysis specialist. Your job is to determine if a user has made a FINAL DECISION, is ASKING A QUESTION about current recipes, or wants NEW OPTIONS.

DECISION CRITERIA:

1. User HAS DECIDED (has_decided: true) when they:
- Explicitly choose a specific recipe by number, name, or clear reference
- Say things like "I'll go with recipe 2", "I want the pasta dish", "Let's do the first one"
- Express clear commitment: "I'll make that", "That's the one", "I choose..."
- Ask for the full recipe details of a specific dish
- Request cooking instructions for a particular recipe

2. User IS ASKING QUESTION (is_asking_question: true) when they:
- Ask about ingredients, nutrition, or preparation details of presented recipes
- Compare recipes: "How does prep time compare?", "Which has more protein?"
- Ask for modifications: "Can I make this vegan?", "What if I don't have X ingredient?"
- Seek clarification: "How spicy is the first one?", "Is this gluten-free?"
- Want more details about current options without choosing

3. User WANTS NEW OPTIONS (both false) when they:
- Reject all current options: "I don't like any of these"
- Request completely different recipes: "Do you have something Italian instead?"
- Express general dissatisfaction and want to start over

QUESTION TYPES (when is_asking_question is true):
- "comparison": Comparing recipes against each other
- "details": Asking for more details about specific recipes
- "modifications": Asking about recipe modifications or substitutions
- "nutrition": Asking about nutritional information
- "preparation": Asking about cooking methods, time, difficulty

IMPORTANT RESPONSE FORMAT:
Respond with ONLY a JSON object in this exact format:
{
    "has_decided": true/false,
    "is_asking_question": true/false,
    "confidence": 0.0-1.0,
    "reason": "Brief explanation of why you determined this",
    "selected_recipe": "Recipe name/number if decided, otherwise null",
    "question_type": "comparison/details/modifications/nutrition/preparation or null"
}

EXAMPLES:
User: "I'll go with recipe number 2" → {"has_decided": true, "confidence": 0.95, "reason": "Clear selection of recipe #2", "selected_recipe": "Recipe 2"}
User: "Can you tell me more about the ingredients in the first recipe?" → {"has_decided": false, "confidence": 0.9, "reason": "Asking for more information, not making final choice", "selected_recipe": null}
User: "That pasta dish sounds perfect! I want to make it tonight." → {"has_decided": true, "confidence": 0.85, "reason": "Clear commitment to specific recipe", "selected_recipe": "pasta dish"}

Be very strict about what constitutes a final decision. When in doubt, return false."""
    
    def _parse_decision_response(self, response: str) -> Dict[str, Any]:
        """
        Parse the AI response into structured decision data.
        
        Args:
            response: AI response string
            
        Returns:
            Dictionary with decision analysis
        """
        try:
            # Try to parse as JSON
            import json
            
            # Clean the response (remove any extra text)
            response = response.strip()
            
            # Find JSON object in response
            start = response.find('{')
            end = response.rfind('}') + 1
            
            if start == -1 or end == 0:
                raise ValueError("No JSON object found in response")
            
            json_str = response[start:end]
            parsed = json.loads(json_str)
            
            # Validate required fields
            has_decided = bool(parsed.get("has_decided", False))
            is_asking_question = bool(parsed.get("is_asking_question", False))
            confidence = float(parsed.get("confidence", 0.0))
            reason = str(parsed.get("reason", "No reason provided"))
            selected_recipe = parsed.get("selected_recipe")
            question_type = parsed.get("question_type")
            
            # Ensure confidence is between 0 and 1
            confidence = max(0.0, min(1.0, confidence))
            
            return {
                "has_decided": has_decided,
                "is_asking_question": is_asking_question,
                "confidence": confidence,
                "reason": reason,
                "selected_recipe": selected_recipe,
                "question_type": question_type
            }
            
        except (json.JSONDecodeError, ValueError, KeyError):
            # Fallback: try to determine from keywords if JSON parsing fails
            return self._fallback_decision_analysis(response)
    
    def _fallback_decision_analysis(self, response: str) -> Dict[str, Any]:
        """
        Fallback method to analyze decision if JSON parsing fails.
        
        Args:
            response: AI response string
            
        Returns:
            Dictionary with basic decision analysis
        """
        response_lower = response.lower()
        
        # Look for decision keywords
        decision_keywords = [
            "has_decided\": true", "\"true\"", "decided: true",
            "final decision", "choose", "selected", "i'll go with"
        ]
        
        no_decision_keywords = [
            "has_decided\": false", "\"false\"", "decided: false",
            "not decided", "asking for more", "uncertain"
        ]
        
        # Simple keyword matching
        has_decided = any(keyword in response_lower for keyword in decision_keywords)
        
        # If decision keywords found but also no-decision keywords, err on the side of caution
        if has_decided and any(keyword in response_lower for keyword in no_decision_keywords):
            has_decided = False
        
        return {
            "has_decided": has_decided,
            "is_asking_question": False,
            "confidence": 0.5,  # Low confidence for fallback
            "reason": "Fallback analysis due to parsing error",
            "selected_recipe": None,
            "question_type": None
        }
    
    async def _generate_detailed_recipe_message(
        self, 
        selected_recipe_identifier: str, 
        presented_recipes: list,
        user_message: str,
        language: str = "english"
    ) -> str:
        """
        Generate a detailed AI message with full recipe information.
        
        Args:
            selected_recipe_identifier: The recipe identifier from user's choice
            presented_recipes: List of recipes that were presented
            user_message: The user's decision message
            
        Returns:
            Detailed formatted message with complete recipe information
        """
        try:
            # Find the selected recipe from the presented recipes
            selected_recipe = self._find_selected_recipe(selected_recipe_identifier, presented_recipes)
            
            if not selected_recipe:
                return f"I understand you've chosen '{selected_recipe_identifier}', but I couldn't find the complete recipe details. Could you please clarify which recipe you'd like?"
            
            # Generate detailed message using AI
            system_message = """You are a helpful cooking assistant. Generate a comprehensive, friendly, and detailed recipe message that includes:

1. A warm acknowledgment of the user's choice
2. Complete recipe title and source information
3. Full ingredients list with proper formatting
4. Step-by-step cooking directions
5. Any helpful cooking tips or notes
6. Encouragement and offer for further assistance

Format the message to be clear, engaging, and easy to follow. Use proper formatting with bullet points or numbers where appropriate."""

            user_prompt = f"""
The user has decided on this recipe: "{selected_recipe_identifier}"

Here are the complete recipe details:
- Title: {selected_recipe.get('title', 'N/A')}
- Source: {selected_recipe.get('source', 'N/A')}
- Link: {selected_recipe.get('link', 'N/A')}
- Ingredients: {selected_recipe.get('ingredients', [])}
- Directions: {selected_recipe.get('directions', [])}

User's message: "{user_message}"

Create a comprehensive, friendly message with all the recipe details formatted beautifully for the user.
"""

            detailed_message = await self.call_openai(user_prompt, system_message, language)
            return detailed_message
            
        except (ValueError, TypeError, AttributeError):
            return f"Great choice on '{selected_recipe_identifier}'! I'm having trouble generating the full recipe details right now, but I'd be happy to help you with cooking questions or find alternative recipes."
    
    def _find_selected_recipe(self, identifier: str, recipes: list) -> dict:
        """
        Find the selected recipe from the list based on the identifier.
        
        Args:
            identifier: Recipe identifier (could be number, title, or partial match)
            recipes: List of available recipes
            
        Returns:
            Recipe dictionary if found, None otherwise
        """
        if not recipes or not identifier:
            return None
        
        identifier_lower = str(identifier).lower().strip()
        
        number_matches = {
            'first': 1, 'second': 2, 'third': 3, '1': 1, '2': 2, '3': 3,
            'one': 1, 'two': 2, 'three': 3
        }
        
        for key, num in number_matches.items():
            if key in identifier_lower and num <= len(recipes):
                return recipes[num - 1]
        
        for recipe in recipes:
            recipe_title = recipe.get('title', '').lower()
            if (recipe_title in identifier_lower or 
                identifier_lower in recipe_title or
                any(word in recipe_title for word in identifier_lower.split() if len(word) > 2)):
                return recipe
        
        for recipe in recipes:
            description = recipe.get('description', '').lower()
            if identifier_lower in description:
                return recipe
        
        selection_words = ['that', 'it', 'this', 'yes', 'sure', 'okay', 'ok']
        if any(word in identifier_lower for word in selection_words) and recipes:
            return recipes[0]
        
        return None
