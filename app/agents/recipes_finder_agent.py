"""
Recipes Finder Agent - Finds the most similar recipes based on user preferences and input.
"""

import os
from typing import Dict, Any, List
from app.agents.base_agent import BaseAgent
import openai
import chromadb
from dotenv import load_dotenv

load_dotenv()


class RecipesFinderAgent(BaseAgent):
    """
    Agent specialized in finding the 3 most similar recipes based on user input
    and conversation preferences using vector similarity search.
    """
    
    def __init__(self):
        super().__init__(
            name="RecipesFinderAgent",
            model="gpt-3.5-turbo"
        )
        self.embedding_model = os.getenv("EMBEDDING_MODEL", "text-embedding-3-large")
        self.chroma_client = chromadb.HttpClient(host='localhost', port=8000)
        self.collection = self.chroma_client.get_or_create_collection(name="recipes")
        
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process recipe search requests.
        
        Args:
            input_data: Dictionary with keys:
                - query: The search query for recipes
                - preferences: Optional user preferences from conversation
                - dietary_restrictions: Optional dietary restrictions
                
        Returns:
            Dictionary with the 3 most similar recipes
        """
        query = input_data.get("query", "")
        preferences = input_data.get("preferences", {})
        dietary_restrictions = input_data.get("dietary_restrictions", [])
        
        if not query:
            return {"error": "No search query provided"}
        
        try:
            enhanced_query = self._enhance_query_with_preferences(query, preferences, dietary_restrictions)
            
            query_embedding = await self._get_query_embedding(enhanced_query)
            
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=3
            )
            
            recipes = self._format_recipe_results(results, enhanced_query)
            
            return {
                "agent": self.name,
                "original_query": query,
                "enhanced_query": enhanced_query,
                "recipes": recipes,
                "status": "success"
            }
            
        except Exception as e:
            return {
                "agent": self.name,
                "error": f"Error finding recipes: {str(e)}",
                "status": "error"
            }
    
    def _enhance_query_with_preferences(self, query: str, preferences, dietary_restrictions: List[str]) -> str:
        """
        Enhance the search query with user preferences and dietary restrictions.
        
        Args:
            query: Original search query
            preferences: User preferences (can be dict or list)
            dietary_restrictions: List of dietary restrictions
            
        Returns:
            Enhanced query string
        """
        enhanced_parts = [query]
        
        if dietary_restrictions:
            enhanced_parts.extend(dietary_restrictions)
        
        if preferences:
            if isinstance(preferences, list):
                enhanced_parts.extend(preferences)
            elif isinstance(preferences, dict):
                if preferences.get("cuisine_type"):
                    enhanced_parts.append(preferences["cuisine_type"])
                if preferences.get("meal_type"):
                    enhanced_parts.append(preferences["meal_type"])
                if preferences.get("cooking_time"):
                    enhanced_parts.append(f"{preferences['cooking_time']} minutes")
                if preferences.get("difficulty"):
                    enhanced_parts.append(preferences["difficulty"])
                if preferences.get("ingredients"):
                    enhanced_parts.extend(preferences["ingredients"])
        
        return " ".join(enhanced_parts)
    
    async def _get_query_embedding(self, query: str) -> List[float]:
        """
        Get embedding for the query using OpenAI's embedding model.
        
        Args:
            query: The query to embed
            
        Returns:
            List of floats representing the query embedding
        """
        response = openai.Embedding.create(
            model=self.embedding_model,
            input=[query]
        )
        return response.data[0].embedding
    
    def _format_recipe_results(self, results: Dict, query: str) -> List[Dict[str, Any]]:
        """
        Format the search results into a readable format.
        
        Args:
            results: Raw results from ChromaDB
            query: The search query used
            
        Returns:
            List of formatted recipe dictionaries
        """
        formatted_recipes = []
        
        for i, doc in enumerate(results['documents'][0]):
            metadata = results['metadatas'][0][i] if results['metadatas'][0] else {}
            distance = results['distances'][0][i] if results.get('distances') else None
            
            recipe = {
                "rank": i + 1,
                "title": metadata.get('title', 'N/A'),
                "link": metadata.get('link', 'N/A'),
                "source": metadata.get('source', 'N/A'),
                "description": doc[:300] + "..." if len(doc) > 300 else doc,
                "similarity_score": 1 - distance if distance is not None else None,
                "metadata": metadata
            }
            
            formatted_recipes.append(recipe)
        
        return formatted_recipes
