"""
AI Orchestrator - Coordinates and manages different AI agents.
Single entry point for complete recipe workflows.
"""

from typing import Dict, Any
from enum import Enum

# Backward compatibility - TaskType enum for legacy endpoints
class TaskType(Enum):
    TEXT_ANALYSIS = "text_analysis"
    CONTENT_GENERATION = "content_generation" 
    IMAGE_GENERATION = "image_generation"
    USER_PREFERENCES = "user_preferences"
    RECIPES_FINDER = "recipes_finder"
    RECIPE_OPTIONS = "recipe_options"
    RECIPE_DECISION = "recipe_decision"

# Import agents
from app.agents.recipes_finder_agent import RecipesFinderAgent
from app.agents.user_preferences_agent import UserPreferencesAgent
from app.agents.image_generation_agent import ImageGenerationAgent
from app.agents.recipe_options_agent import RecipeOptionsAgent
from app.agents.recipe_decision_agent import RecipeDecisionAgent
from app.agents.recipe_qa_agent import RecipeQAAgent
from app.agents.language_detector import LanguageDetector


class AIOrchestrator:
    """
    Orchestrator that manages and coordinates different AI agents.
    Provides a single entry point for handling complete recipe workflows.
    """
    
    def __init__(self):
        """Initialize the orchestrator with available agents."""
        self._initialize_agents()
        
    def _initialize_agents(self):
        """Initialize and register all available agents."""
        try:
            self.user_preferences_agent = UserPreferencesAgent()
            self.recipes_finder_agent = RecipesFinderAgent()
            self.recipe_options_agent = RecipeOptionsAgent()
            self.recipe_decision_agent = RecipeDecisionAgent()
            self.recipe_qa_agent = RecipeQAAgent()
            self.image_generation_agent = ImageGenerationAgent()
            self.language_detector = LanguageDetector()
            print("Initialized all agents successfully")
        except (ImportError, ValueError, AttributeError) as e:
            print(f"Error initializing agents: {e}")
            raise
    
    async def handle_message(self, message: str, conversation_id: str) -> Dict[str, Any]:
        """
        Main orchestrator method that handles the complete recipe workflow.
        
        Args:
            message: User's message content
            conversation_id: ID of the conversation
            
        Returns:
            Streamed responses with human-friendly messages
        """
        try:
            from app.database.database_manager import DatabaseManager
            db_manager = DatabaseManager()
            
            # Get conversation messages to determine if this is the first message
            messages = db_manager.get_messages(conversation_id)
            is_first_message = len(messages) <= 1  # Only the user's current message
            
            # Detect conversation language
            conversation_language = await self._detect_conversation_language(
                message, conversation_id, messages, db_manager
            )
            
            if is_first_message:
                # First message flow: preferences → recipes → options → stream
                return await self._handle_first_message(message, conversation_id, db_manager, conversation_language)
            else:
                # Subsequent message flow: check decision first
                return await self._handle_subsequent_message(message, conversation_id, messages, db_manager, conversation_language)
                
        except (ImportError, ValueError, AttributeError) as e:
            return {
                "error": f"Orchestrator error: {str(e)}",
                "success": False,
                "timestamp": self._get_timestamp()
            }
    
    async def _detect_conversation_language(
        self, message: str, conversation_id: str, messages: list, db_manager
    ) -> str:
        """
        Detect and update the conversation language based on the current message.
        
        Args:
            message: Current user message
            conversation_id: ID of the conversation
            messages: Previous messages in the conversation
            db_manager: Database manager instance
            
        Returns:
            Detected language code
        """
        try:
            # Get existing conversation to check if language is already detected
            conversation = db_manager.get_conversation(conversation_id)
            
            # If conversation exists and has high confidence language, use it
            if (conversation and conversation.language != "english" and 
                conversation.language_confidence > 0.7):
                return conversation.language
            
            # Prepare conversation context for language detection
            context_messages = []
            for msg in messages[-3:]:  # Last 3 messages for context
                context_messages.append({
                    "role": msg.sender,
                    "content": msg.message
                })
            
            # Detect language
            detected_language, confidence = await self.language_detector.detect_language(
                message, context_messages
            )
            
            # Update conversation with detected language if confidence is reasonable
            if confidence > 0.6:
                db_manager.update_conversation(
                    conversation_id=conversation_id,
                    language=detected_language,
                    language_confidence=confidence
                )
            
            return detected_language
            
        except (ImportError, ValueError, AttributeError) as e:
            print(f"Error detecting language: {e}")
            return "english"  # Fallback to English
    
    async def _handle_first_message(self, message: str, conversation_id: str, db_manager, language: str = "english") -> Dict[str, Any]:
        """Handle first message in conversation: preferences → recipes → options → stream"""
        responses = []
        
        # Step 1: Extract user preferences  
        status_message = self._get_status_message("Analyzing your preferences...", language)
        responses.append({"type": "status", "message": status_message})
        
        preferences_result = await self.user_preferences_agent.process({
            "conversation": [],
            "new_message": message,
            "current_preferences": [],
            "language": language
        })
        
        if preferences_result.get("status") != "success":
            return {
                "error": "Failed to extract preferences",
                "responses": responses,
                "success": False
            }
        
        # Step 2: Find recipes based on query and preferences
        status_message = self._get_status_message("Searching for recipes...", language)
        responses.append({"type": "status", "message": status_message})
        
        recipes_result = await self.recipes_finder_agent.process({
            "query": message,
            "preferences": preferences_result.get("preferences", []),
            "dietary_restrictions": [],
            "language": language
        })
        
        if recipes_result.get("status") != "success":
            return {
                "error": "Failed to find recipes",
                "responses": responses,
                "success": False
            }
        
        # Step 3: Format recipe options for presentation
        status_message = self._get_status_message("Preparing recipe options...", language)
        responses.append({"type": "status", "message": status_message})
        
        options_result = await self.recipe_options_agent.process({
            "recipes": recipes_result.get("recipes", []),
            "user_query": message,
            "preferences": preferences_result.get("preferences", []),
            "style": "detailed",
            "language": language
        })
        
        if options_result.get("status") != "success":
            return {
                "error": "Failed to format recipe options",
                "responses": responses,
                "success": False
            }
        
        # Add final AI message to conversation
        ai_message = db_manager.add_message(
            conversation_id=conversation_id,
            sender="assistant",
            message=options_result.get("message", "")
        )
        
        responses.append({
            "type": "final_response",
            "message": options_result.get("message", ""),
            "message_id": ai_message.message_id,
            "recipes": recipes_result.get("recipes", []),
            "preferences": preferences_result.get("preferences", [])
        })
        
        return {
            "success": True,
            "responses": responses,
            "flow_type": "first_message",
            "timestamp": self._get_timestamp()
        }
    
    async def _handle_subsequent_message(self, message: str, conversation_id: str, messages: list, db_manager, language: str = "english") -> Dict[str, Any]:
        """Handle subsequent messages: check decision → follow appropriate flow"""
        responses = []
        
        # Get recent recipes from conversation for decision context
        recent_recipes = self._extract_recent_recipes(messages)
        
        # Step 1: Check if user made a recipe decision
        status_message = self._get_status_message("Understanding your choice...", language)
        responses.append({"type": "status", "message": status_message})
        
        # Convert message objects to dictionaries for the agent
        context_messages = []
        for msg in messages[-5:]:  # Last 5 messages for context
            context_messages.append({
                "role": msg.sender,
                "content": msg.message
            })
        
        for i, recipe in enumerate(recent_recipes):
            print(f"  {i+1}. {recipe}")
        
        decision_result = await self.recipe_decision_agent.process({
            "user_message": message,
            "presented_recipes": recent_recipes,
            "conversation_context": context_messages,
            "conversation_id": conversation_id,
            "language": language
        })
        
        
        if decision_result.get("has_decided", False):
            print("User has decided")
            # User chose a recipe - generate final response + image
            return await self._handle_recipe_selection(conversation_id, decision_result, responses, db_manager, language)
        elif decision_result.get("is_asking_question", False):
            print("User is asking a question")
            # User is asking a question about current recipes - answer it
            return await self._handle_recipe_question(message, conversation_id, recent_recipes, decision_result, responses, db_manager, language, messages)
        else:
            print("No decision or question detected")
            # No decision made and no question - repeat the first message flow
            status_message = self._get_status_message("Let me find new options for you...", language)
            responses.append({"type": "status", "message": status_message})
            return await self._handle_first_message(message, conversation_id, db_manager, language)
    
    async def _handle_recipe_question(
        self, 
        message: str, 
        conversation_id: str, 
        recent_recipes: list, 
        decision_result: Dict, 
        responses: list, 
        db_manager, 
        language: str,
        messages: list
    ) -> Dict[str, Any]:
        """Handle when user is asking a question about current recipes."""
        
        # Add status message for answering the question
        status_message = self._get_status_message("Analyzing your question...", language)
        responses.append({"type": "status", "message": status_message})
        
        # Convert message objects to dictionaries for the Q&A agent
        context_messages = []
        for msg in messages[-5:]:  # Last 5 messages for context
            context_messages.append({
                "role": msg.sender,
                "content": msg.message
            })
        
        # Use Recipe Q&A agent to answer the question
        qa_result = await self.recipe_qa_agent.process({
            "user_question": message,
            "presented_recipes": recent_recipes,
            "question_type": decision_result.get("question_type", "general"),
            "conversation_context": context_messages,
            "language": language
        })
        
        if qa_result.get("status") == "success":
            # Add Q&A response to conversation
            qa_message = qa_result.get("message", "")
            ai_message = db_manager.add_message(
                conversation_id=conversation_id,
                sender="assistant", 
                message=qa_message
            )
            
            responses.append({
                "type": "final_response",
                "message": qa_message,
                "message_id": ai_message.message_id,
                "question_type": decision_result.get("question_type"),
                "recipes_discussed": len(recent_recipes)
            })
            
            return {
                "success": True,
                "responses": responses,
                "flow_type": "recipe_question",
                "question_type": decision_result.get("question_type"),
                "timestamp": self._get_timestamp()
            }
        else:
            # Fallback if Q&A fails
            fallback_message = self._get_qa_fallback_message(language)
            ai_message = db_manager.add_message(
                conversation_id=conversation_id,
                sender="assistant",
                message=fallback_message
            )
            
            responses.append({
                "type": "final_response",
                "message": fallback_message,
                "message_id": ai_message.message_id,
                "error": qa_result.get("error", "Unknown error")
            })
            
            return {
                "success": False,
                "responses": responses,
                "flow_type": "recipe_question_error",
                "error": qa_result.get("error", "Q&A processing failed"),
                "timestamp": self._get_timestamp()
            }
    
    async def _handle_recipe_selection(self, conversation_id: str, decision_result: Dict, responses: list, db_manager, language: str = "english") -> Dict[str, Any]:
        """Handle when user has selected a recipe: detailed response + image generation"""
        
        # If recipe decision agent already generated detailed message, use it
        if decision_result.get("generated_message"):
            final_message = decision_result["generated_message"]["content"]
            message_id = decision_result["generated_message"].get("message_id")
            responses.append({
                "type": "recipe_details",
                "message": final_message,
                "message_id": message_id,
                "selected_recipe": decision_result.get("selected_recipe")
            })
        else:
            # Fallback message if no detailed recipe was generated
            final_message = self._get_recipe_selection_message(
                decision_result.get("selected_recipe", "the recipe"), 
                language
            )
            ai_message = db_manager.add_message(
                conversation_id=conversation_id,
                sender="assistant",
                message=final_message
            )
            responses.append({
                "type": "recipe_details",
                "message": final_message,
                "message_id": ai_message.message_id,
                "selected_recipe": decision_result.get("selected_recipe")
            })
        
        # Step 2: Generate image for the selected recipe

        selected_recipe = decision_result.get("selected_recipe", "delicious recipe")
        image_prompt = self._create_realistic_food_prompt(selected_recipe)
        
        image_result = await self.image_generation_agent.process({
            "prompt": image_prompt,
            "size": "1024x1024",
            "quality": "hd",
            "style": "vivid"
        })
        
        if image_result.get("status") == "success":
            # Update conversation with image URL
            db_manager.update_conversation(
                conversation_id=conversation_id,
                image_url=image_result.get("image_url")
            )
            
            # Create a separate message for the image
            image_message = self._get_image_success_message(language)
            image_msg = db_manager.add_message(
                conversation_id=conversation_id,
                sender="assistant",
                message=image_message,
                image_url=image_result.get("image_url")
            )
            
            responses.append({
                "type": "final_response",
                "message": image_message,
                "message_id": image_msg.message_id,
                "image_url": image_result.get("image_url"),
                "selected_recipe": selected_recipe
            })
        else:
            # Create a message even if image generation fails
            fallback_message = self._get_image_fallback_message(language)
            fallback_msg = db_manager.add_message(
                conversation_id=conversation_id,
                sender="assistant",
                message=fallback_message
            )
            
            responses.append({
                "type": "final_response", 
                "message": fallback_message,
                "message_id": fallback_msg.message_id,
                "selected_recipe": selected_recipe
            })
        
        # Mark conversation as finished since recipe selection is complete
        db_manager.update_conversation(
            conversation_id=conversation_id,
            finished=True
        )
        
        return {
            "success": True,
            "responses": responses,
            "flow_type": "recipe_selection",
            "selected_recipe": selected_recipe,
            "image_url": image_result.get("image_url") if image_result.get("status") == "success" else None,
            "conversation_finished": True,
            "timestamp": self._get_timestamp()
        }
    
    def _extract_recent_recipes(self, messages: list) -> list:
        """Extract recently presented recipes from conversation messages"""
        recipes = []
        
        for i, msg in enumerate(reversed(messages[-10:])):  # Check last 10 messages
            
            # Check if this is an assistant message with recipes
            if hasattr(msg, 'sender') and msg.sender == "assistant":
                content = msg.message
            elif isinstance(msg, dict):
                content = msg.get("content", "") or msg.get("message", "")
            else:
                continue
                
            # Look for numbered recipes in message content            
            if "1." in content and ("recipe" in content.lower() or "breakfast" in content.lower() or "**" in content):
                # This is likely a recipe options message - extract basic recipe info
                lines = content.split("\n")
                recipe_count = 0
                for line in lines:
                    line = line.strip()
                    if line.startswith(("1.", "2.", "3.", "4.", "5.")):
                        # Extract recipe title from numbered line
                        try:
                            # Handle formats like "1. **Recipe Name**" or "1. Recipe Name"
                            title_part = line.split(".", 1)[1].strip() if "." in line else line
                            
                            # Clean up markdown formatting
                            title_part = title_part.replace("**", "").strip()
                            
                            # Take first meaningful part (before description)
                            if "(" in title_part:
                                title_part = title_part.split("(")[0].strip()
                            
                            if title_part and len(title_part) > 3:
                                recipe_count += 1
                                recipe_obj = {
                                    "title": title_part,
                                    "rank": recipe_count
                                }
                                recipes.append(recipe_obj)
                        except (IndexError, AttributeError) as e:
                            print(f"DEBUG: Error parsing recipe line: {e}")
                            continue
                
                # If we found recipes, stop looking
                if recipes:
                    print(f"DEBUG: Found {len(recipes)} recipes, stopping search")
                    break
            else:
                print(f"DEBUG: No recipe pattern found in this message")
        
        print(f"DEBUG: _extract_recent_recipes returning {len(recipes)} recipes: {recipes}")
        return recipes
    
    def _create_realistic_food_prompt(self, recipe_name: str) -> str:
        """Create a detailed, realistic prompt for food photography."""
        
        # Clean up the recipe name
        clean_name = recipe_name.lower().strip()
        
        # Base photography style
        base_style = "Professional food photography, natural lighting, shallow depth of field, macro lens, 85mm"
        
        # Realistic settings and styling
        realistic_elements = [
            "shot from 45-degree angle",
            "rustic wooden table surface", 
            "natural kitchen lighting with soft shadows",
            "realistic portions and plating",
            "authentic home-cooked appearance",
            "steam rising from hot food",
            "natural food textures and colors"
        ]
        
        # Food-specific styling based on recipe type
        styling_additions = []
        
        if any(word in clean_name for word in ['pasta', 'spaghetti', 'noodle', 'linguine']):
            styling_additions = [
                "fork twirling pasta",
                "fresh herbs sprinkled on top",
                "ceramic bowl or plate",
                "parmesan cheese shavings"
            ]
        elif any(word in clean_name for word in ['salad', 'bowl', 'greens']):
            styling_additions = [
                "fresh colorful vegetables",
                "wooden salad bowl",
                "fork and knife beside",
                "olive oil drizzle"
            ]
        elif any(word in clean_name for word in ['breakfast', 'toast', 'eggs', 'oats']):
            styling_additions = [
                "morning kitchen atmosphere",
                "coffee cup in background",
                "linen napkin",
                "breakfast table setting"
            ]
        elif any(word in clean_name for word in ['soup', 'stew', 'broth']):
            styling_additions = [
                "ceramic soup bowl",
                "soup spoon",
                "crusty bread on the side",
                "steam visibly rising"
            ]
        else:
            # Generic additions for other recipes
            styling_additions = [
                "clean white plate",
                "simple table setting",
                "fresh garnish",
                "kitchen utensils nearby"
            ]
        
        # Combine all elements
        full_prompt = f"{recipe_name}, {base_style}, {', '.join(realistic_elements[:4])}, {', '.join(styling_additions[:3])}, photorealistic, high resolution, food magazine quality"
        
        return full_prompt

    def _get_status_message(self, message: str, language: str) -> str:
        """
        Get status message in the appropriate language.
        
        Args:
            message: English status message
            language: Target language
            
        Returns:
            Translated status message
        """
        status_translations = {
            "Analyzing your preferences...": {
                "spanish": "Analizando tus preferencias...",
                "french": "Analyse de vos préférences...",
                "german": "Analysiere deine Vorlieben...",
                "italian": "Analizzando le tue preferenze...",
                "portuguese": "Analisando suas preferências..."
            },
            "Searching for recipes...": {
                "spanish": "Buscando recetas...",
                "french": "Recherche de recettes...",
                "german": "Suche nach Rezepten...",
                "italian": "Cercando ricette...",
                "portuguese": "Procurando receitas..."
            },
            "Preparing recipe options...": {
                "spanish": "Preparando opciones de recetas...",
                "french": "Préparation des options de recettes...",
                "german": "Rezeptoptionen vorbereiten...",
                "italian": "Preparando le opzioni delle ricette...",
                "portuguese": "Preparando opções de receitas..."
            },
            "Understanding your choice...": {
                "spanish": "Entendiendo tu elección...",
                "french": "Comprendre votre choix...",
                "german": "Verstehe deine Wahl...",
                "italian": "Comprendendo la tua scelta...",
                "portuguese": "Entendendo sua escolha..."
            },
            "Analyzing your question...": {
                "spanish": "Analizando tu pregunta...",
                "french": "Analyse de votre question...",
                "german": "Analysiere deine Frage...",
                "italian": "Analizzando la tua domanda...",
                "portuguese": "Analisando sua pergunta..."
            },
            "Let me find new options for you...": {
                "spanish": "Déjame encontrar nuevas opciones para ti...",
                "french": "Laissez-moi trouver de nouvelles options pour vous...",
                "german": "Lass mich neue Optionen für dich finden...",
                "italian": "Lasciami trovare nuove opzioni per te...",
                "portuguese": "Deixe-me encontrar novas opções para você..."
            }
        }
        
        if language == "english" or message not in status_translations:
            return message
        
        return status_translations[message].get(language, message)

    def _get_recipe_selection_message(self, selected_recipe: str, language: str) -> str:
        """
        Get recipe selection message in the appropriate language.
        
        Args:
            selected_recipe: Name of the selected recipe
            language: Target language
            
        Returns:
            Translated recipe selection message
        """
        templates = {
            "english": f"Great choice! You've selected: {selected_recipe}. I'll help you get started with cooking!",
            "spanish": f"¡Excelente elección! Has seleccionado: {selected_recipe}. ¡Te ayudaré a empezar a cocinar!",
            "french": f"Excellent choix! Vous avez sélectionné: {selected_recipe}. Je vais vous aider à commencer la cuisine!",
            "german": f"Ausgezeichnete Wahl! Sie haben ausgewählt: {selected_recipe}. Ich helfe Ihnen beim Kochen!",
            "italian": f"Ottima scelta! Hai selezionato: {selected_recipe}. Ti aiuterò a iniziare a cucinare!",
            "portuguese": f"Excelente escolha! Você selecionou: {selected_recipe}. Vou te ajudar a começar a cozinhar!"
        }
        
        return templates.get(language, templates["english"])

    def _get_image_success_message(self, language: str) -> str:
        """
        Get image success message in the appropriate language.
        
        Args:
            language: Target language
            
        Returns:
            Translated image success message
        """
        messages = {
            "english": "Here's a beautiful image of your selected recipe!",
            "spanish": "¡Aquí tienes una hermosa imagen de tu receta seleccionada!",
            "french": "Voici une belle image de votre recette sélectionnée!",
            "german": "Hier ist ein schönes Bild Ihres ausgewählten Rezepts!",
            "italian": "Ecco una bella immagine della tua ricetta selezionata!",
            "portuguese": "Aqui está uma bela imagem da sua receita selecionada!"
        }
        
        return messages.get(language, messages["english"])

    def _get_image_fallback_message(self, language: str) -> str:
        """
        Get image fallback message in the appropriate language.
        
        Args:
            language: Target language
            
        Returns:
            Translated image fallback message
        """
        messages = {
            "english": "Your recipe is ready! (Image generation temporarily unavailable)",
            "spanish": "¡Tu receta está lista! (Generación de imagen temporalmente no disponible)",
            "french": "Votre recette est prête! (Génération d'image temporairement indisponible)",
            "german": "Ihr Rezept ist fertig! (Bildgenerierung vorübergehend nicht verfügbar)",
            "italian": "La tua ricetta è pronta! (Generazione di immagini temporaneamente non disponibile)",
            "portuguese": "Sua receita está pronta! (Geração de imagem temporariamente indisponível)"
        }
        
        return messages.get(language, messages["english"])

    def _get_qa_fallback_message(self, language: str) -> str:
        """
        Get Q&A fallback message in the appropriate language.
        
        Args:
            language: Target language
            
        Returns:
            Translated Q&A fallback message
        """
        messages = {
            "english": "I'm having trouble answering your question right now. Could you try rephrasing it or ask something else about the recipes?",
            "spanish": "Tengo problemas para responder tu pregunta ahora mismo. ¿Podrías reformularla o preguntar algo más sobre las recetas?",
            "french": "J'ai du mal à répondre à votre question en ce moment. Pourriez-vous la reformuler ou poser autre chose sur les recettes?",
            "german": "Ich habe Schwierigkeiten, Ihre Frage zu beantworten. Könnten Sie sie umformulieren oder etwas anderes über die Rezepte fragen?",
            "italian": "Ho difficoltà a rispondere alla tua domanda in questo momento. Potresti riformularla o chiedere qualcos'altro sulle ricette?",
            "portuguese": "Estou com dificuldades para responder sua pergunta agora. Você poderia reformulá-la ou perguntar outra coisa sobre as receitas?"
        }
        
        return messages.get(language, messages["english"])

    def _get_timestamp(self) -> str:
        """Get current timestamp as string."""
        from datetime import datetime
        return datetime.now().isoformat()


# Example usage for testing
async def test_orchestrator():
    """Test the orchestrator with sample inputs."""
    orchestrator = AIOrchestrator()
    
    # Test first message
    result = await orchestrator.handle_message(
        message="I want a healthy vegan breakfast recipe",
        conversation_id="test_conv_1"
    )
    print("First message result:", result)
    
    # Test subsequent message (recipe decision)
    result = await orchestrator.handle_message(
        message="I'll go with recipe number 2",
        conversation_id="test_conv_1"
    )
    print("Recipe selection result:", result)


if __name__ == "__main__":
    import asyncio
    asyncio.run(test_orchestrator())
