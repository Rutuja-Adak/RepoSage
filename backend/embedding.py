
_model = None


def get_model():
    """Load the embedding model only when first needed."""
    global _model

    if _model is None:
        from sentence_transformers import SentenceTransformer

        print("Loading embedding model on CPU...")

        _model = SentenceTransformer(
            "all-MiniLM-L6-v2",
            device="cpu"
        )

        print("Embedding model loaded successfully!")

    return _model


def generate_embedding(text):
    """Generate an embedding for a single text."""
    model = get_model()

    embedding = model.encode(
        text,
        convert_to_numpy=True,
        show_progress_bar=False
    )

    return embedding.tolist()


def generate_embeddings(texts):
    """Generate embeddings in small batches to reduce peak memory."""
    if not texts:
        return []

    model = get_model()

    all_embeddings = []

    batch_size = 1

    for start in range(0, len(texts), batch_size):
        batch = texts[start:start + batch_size]

        embeddings = model.encode(
            batch,
            batch_size=1,
            convert_to_numpy=True,
            show_progress_bar=False
        )

        all_embeddings.extend(embeddings.tolist())

    return all_embeddings
