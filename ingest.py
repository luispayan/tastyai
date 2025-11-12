import os
import ast
import csv
from dotenv import load_dotenv
import openai
import chromadb

load_dotenv()

openai.api_key = os.getenv("OPENAI_API_KEY")
CHROMA_DIR = os.path.abspath(".chroma")
BATCH_SIZE = os.getenv("BATCH_SIZE", 100)
CSV_PATH = os.getenv("CSV_PATH", "data/recipes.csv")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-large")

def parse_list_column(x):
    """Parse a string representation of a list into an actual list."""
    if not x or x.strip() == "":
        return []
    if isinstance(x, list):
        return x
    try:
        val = ast.literal_eval(x)
        if isinstance(val, list):
            return [str(v) for v in val]
        return [str(val)]
    except Exception:
        return [s.strip() for s in str(x).split(',') if s.strip()]

def make_doc_text(title, ingredients, directions):
    """Create document text from recipe components."""
    ing = "\n".join(ingredients) if ingredients else ""
    steps = "\n".join(directions) if directions else ""

    return f"Title: {title}\n\nIngredients:\n{ing}\n\nDirections:\n{steps}"

print(f"Reading CSV file: {CSV_PATH}")
recipes = []
with open(CSV_PATH, 'r', encoding='utf-8') as file:
    reader = csv.DictReader(file)

    for row in reader:
        recipes.append(row)

print(f"Found {len(recipes)} recipes in CSV")

texts, metadatas, ids = [], [], []
for i, recipe in enumerate(recipes):
    # Clean and parse data
    title = recipe.get("title", "").strip()
    ingredients = parse_list_column(recipe.get("ingredients", ""))
    directions = parse_list_column(recipe.get("directions", ""))
    ner = parse_list_column(recipe.get("NER", ""))

    # Create document text
    text = make_doc_text(title, ingredients, directions)

    # Create metadata
    meta = {
        "title": title,
        "link": recipe.get("link", ""),
        "source": recipe.get("source", ""),
        "ingredients": ", ".join(ingredients[:50]),
        "ner": ", ".join(ner[:50]) if ner else "",
    }

    texts.append(text)
    metadatas.append(meta)
    ids.append(str(i))

    # Progress indicator
    if (i + 1) % 1000 == 0:
        print(f"Processed {i + 1} recipes...")

print(f"Prepared {len(texts)} documents for embedding")

print("Building embeddings with OpenAI ...")

# Create Chroma client and collection
chroma_client = chromadb.HttpClient(host='localhost', port=8000)

collection = chroma_client.get_or_create_collection(name="recipes")

# Generating embeddings in batches
for i in range(0, len(texts), BATCH_SIZE):
    batch_texts = texts[i : i + BATCH_SIZE]
    batch_ids = ids[i : i + BATCH_SIZE]
    batch_metadatas = metadatas[i : i + BATCH_SIZE]

    response = openai.Embedding.create(
        model=EMBEDDING_MODEL,
        input=batch_texts
    )

    embeddings = [item.embedding for item in response.data]
    collection.add(ids=batch_ids,embeddings=embeddings,documents=batch_texts,metadatas=batch_metadatas)

print(f"✅ Ingestion complete. Persisted to {CHROMA_DIR} ({len(texts)} docs)")
