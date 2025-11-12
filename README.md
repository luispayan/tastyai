# AI Recipe Assistant - Multi-Language Support

An intelligent recipe assistant that understands and responds in multiple languages, providing personalized recipe recommendations based on user preferences.

### Language Features
- **Automatic Detection**: The system detects your language from the first message
- **Consistent Responses**: All replies maintain the same language throughout the conversation
- **Natural Translations**: Status messages and responses are naturally translated
- **Cultural Context**: Recipe recommendations consider cultural preferences

## 🚀 Quick Start

### Create environment and install dependencies: ###

uv venv
uv pip install -r requirements.txt

### Activate the environment ###
source .venv/bin/activate

### Start and prepare ChromaDB (Required for recipe search)
```bash
# In a separate terminal
uv run chroma run --host localhost --port 8000
# For this step, you will need to download the recipes dataset and put it inside /data/recipes.csv
uv run ingest.py
```

### Set up environment variables
```bash
# Copy and configure your API keys
cp .env.example .env
# Edit .env with your OpenAI API key
```

### Run the application
```bash
# Start the API server
source .venv/bin/activate && uv run python run_api.py

# Start the Frontend
cd frontend && npm install && npm run dev
```

## ❓ Recipe Q&A Feature

The AI Assistant now supports intelligent Q&A about presented recipes! Instead of searching for new recipes when you have questions, it can answer questions about current options.

### Supported Question Types:
- **Comparisons**: "How does prep time compare?", "Which has more protein?"
- **Details**: "What ingredients are in recipe 1?", "Tell me more about the pasta dish"
- **Modifications**: "Can I make this vegan?", "What if I don't have X ingredient?"
- **Nutrition**: "Which recipe is lower in carbs?", "How many calories?"
- **Preparation**: "How difficult is this to make?", "Can I prep ahead?"

### Example Q&A Flow:
```
User: "I want a healthy breakfast recipe"
Assistant: [Presents 3 recipe options]

User: "How does the prep time compare between recipe 1 and 2?"
Assistant: "Recipe 1 takes about 10 minutes while Recipe 2 takes 25 minutes..."

User: "Can I make the first recipe vegan?"
Assistant: "Yes! Here are some vegan substitutions for Recipe 1..."

User: "Perfect, I'll go with recipe 1 then"
Assistant: [Provides full recipe details + image]
```

## 💬 Multi-Language Example Conversations

### English
```
User: "I want a healthy vegan breakfast recipe"
Assistant: "Analyzing your preferences... Here are some great vegan breakfast options!"
```

### Spanish
```
Usuario: "Quiero una receta de desayuno vegano saludable" 
Asistente: "Analizando tus preferencias... ¡Aquí tienes excelentes opciones veganas!"
```

### French
```
Utilisateur: "Je veux une recette de petit-déjeuner végétalien sain"
Assistant: "Analyse de vos préférences... Voici d'excellentes options végétaliennes!"
```

## 📚 Documentation

- **[Multi-Language Documentation](MULTILINGUAL_DOCUMENTATION.md)**: Comprehensive guide to the multilingual features
- **[CRUD API Documentation](CRUD_API_DOCUMENTATION.md)**: API endpoints and usage
- **[Recipe Decision Agent](RECIPE_DECISION_AGENT.md)**: Decision-making system docs
- **[Recipe Options Agent](RECIPE_OPTIONS_AGENT.md)**: Recipe formatting system docs

### Environment Variables

Required in `.env` file:
```
OPENAI_API_KEY=your_openai_api_key
EMBEDDING_MODEL=text-embedding-3-large
```
