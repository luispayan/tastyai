"""
Image Generation Agent - Creates images using OpenAI's DALL-E API.
"""

from typing import Dict, Any
import openai
from app.agents.base_agent import BaseAgent


class ImageGenerationAgent(BaseAgent):
    """
    Agent specialized in image generation using OpenAI's DALL-E API.
    Can create images from text descriptions with various sizes and styles.
    """
    
    def __init__(self):
        super().__init__(
            name="ImageGenerationAgent",
            model="dall-e-3"
        )
        
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process image generation requests.
        
        Args:
            input_data: Dictionary with keys:
                - prompt: The text description for image generation
                - size: Image size ('1024x1024', '1792x1024', '1024x1792')
                - quality: Image quality ('standard', 'hd')
                - style: Image style ('vivid', 'natural')
                - model: DALL-E model ('dall-e-2', 'dall-e-3')
                
        Returns:
            Dictionary with image generation results
        """
        prompt = input_data.get("prompt", "")
        size = input_data.get("size", "1024x1024")
        quality = input_data.get("quality", "standard")
        style = input_data.get("style", "vivid")
        model = input_data.get("model", self.model)
        
        if not prompt:
            return {"error": "No prompt provided for image generation"}
        
        valid_sizes_dalle3 = ["1024x1024", "1792x1024", "1024x1792"]
        valid_sizes_dalle2 = ["256x256", "512x512", "1024x1024"]
        
        if model == "dall-e-3":
            if size not in valid_sizes_dalle3:
                return {
                    "error": f"Invalid size for DALL-E 3. Valid sizes: {valid_sizes_dalle3}"
                }
        elif model == "dall-e-2":
            if size not in valid_sizes_dalle2:
                return {
                    "error": f"Invalid size for DALL-E 2. Valid sizes: {valid_sizes_dalle2}"
                }
        
        if model == "dall-e-3":
            if quality not in ["standard", "hd"]:
                return {"error": "Quality must be 'standard' or 'hd' for DALL-E 3"}
            if style not in ["vivid", "natural"]:
                return {"error": "Style must be 'vivid' or 'natural' for DALL-E 3"}
        
        try:
            params = {
                "model": model,
                "prompt": prompt,
                "size": size,
                "n": 1,
            }
            
            if model == "dall-e-3":
                params["quality"] = quality
                params["style"] = style
            
            response = openai.Image.create(**params)
            
            image_data = response.data[0]
            
            return {
                "agent": self.name,
                "model": model,
                "prompt": prompt,
                "size": size,
                "quality": quality if model == "dall-e-3" else None,
                "style": style if model == "dall-e-3" else None,
                "image_url": image_data.url,
                "revised_prompt": getattr(image_data, 'revised_prompt', None),
                "status": "success"
            }
            
        except Exception as e:
            return {
                "agent": self.name,
                "error": f"Error generating image: {str(e)}",
                "prompt": prompt,
                "status": "failed"
            }
