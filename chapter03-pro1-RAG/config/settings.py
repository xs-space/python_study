from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # OpenAI API key
    OPENAI_API_KEY: str

    # Pinecone API key
    PINECONE_API_KEY: str

    # Pinecone environment
    PINECONE_ENVIRONMENT: str

    # Pinecone index name
    PINECONE_INDEX_NAME: str

    # Pinecone namespace
    PINECONE_NAMESPACE: str

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        ignore_extra = True


settings = Settings()
