from openai import OpenAI
import streamlit as st

from core.config import config


class EmbeddingService:
    def __init__(self):
        if not config.openai_api_key:
            raise ValueError("OPENAI_API_KEY is missing.")

        self.client = OpenAI(api_key=config.openai_api_key)
        self.model = config.embedding_model

    def embed_text(self, text: str) -> list[float]:
        text = text.replace("\n", " ").strip()

        if not text:
            raise ValueError("Cannot embed empty text.")

        st.info(f"Calling OpenAI embeddings API for 1 text using model: {self.model}")

        response = self.client.embeddings.create(
            model=self.model,
            input=text,
        )

        st.success("OpenAI embeddings API call completed.")

        return response.data[0].embedding

    def embed_texts(self, texts: list[str], batch_size: int = 50) -> list[list[float]]:
        embeddings: list[list[float]] = []

        cleaned = [text.replace("\n", " ").strip() for text in texts if text.strip()]

        st.info(
            f"Calling OpenAI embeddings API for {len(cleaned)} texts using model: {self.model}"
        )

        for start in range(0, len(cleaned), batch_size):
            batch = cleaned[start : start + batch_size]

            st.write(f"Embedding batch {start // batch_size + 1}: {len(batch)} texts")

            response = self.client.embeddings.create(
                model=self.model,
                input=batch,
            )

            embeddings.extend([item.embedding for item in response.data])

        st.success(
            f"OpenAI embeddings API completed. Generated {len(embeddings)} embeddings."
        )

        return embeddings
