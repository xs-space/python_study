import sys

sys.path.append("chapter03-pro1")

from config.settings import settings
from utils.logger import get_logger

logger = get_logger(__name__)

logger.info(settings.OLLAMA_BASE_URL)
logger.info(settings.OLLAMA_API_KEY)
logger.info(settings.OLLAMA_MODEL)


from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from config.settings import settings

# 1. 连接本地 Ollama 模型
llm = ChatOllama(
    base_url=settings.OLLAMA_BASE_URL,
    model=settings.OLLAMA_MODEL,
    temperature=0.7,
)

# 2. 构建一个最简单的提示词模板
prompt = ChatPromptTemplate.from_messages(
    [
        ("system", "你是一个乐于助人的 AI 助手。"),
        ("human", "{question}"),
    ]
)

# 3. 串联成链：Prompt -> Model -> 输出解析
chain = prompt | llm | StrOutputParser()

# 4. 流式调用
print("🤖 模型回复：")
for chunk in chain.stream({"question": "帮我写一部500子重生小说"}):
    # 实时打印每一个字/词，不换行，并强制刷新输出缓冲区
    print(chunk, end="", flush=True)
print()  # 最后换行
