import logging
from typing import List

import asyncmy
import pymysql
import os

from sqlalchemy.util import await_only

from configuration.config import *
from langchain_huggingface import HuggingFaceEmbeddings

# ==================== 全局单例（在 FastAPI startup 时初始化） ====================
mysql_pool = None  # MySQL 连接池（全局只创建一次）
milvus_client = None  # Milvus 异步客户端（全局只创建一次）
embedding_model = None  # Embedding 模型（可复用）
llm = None  # LLM 实例（复用）
milvus_collection_name: str | None = None
redis_client = None
agent = None
checkpointer = None
# ==================== 初始化状态标志 ====================
# 新增：记录各组件初始化状态
_mysql_initialized = False
_milvus_initialized = False
_embedding_initialized = False
_llm_initialized = False
_redis_initialized = False
_agent_initialized = False


async def init_mysql_pool():
    global mysql_pool, _mysql_initialized
    config = {
        "host": os.getenv("MYSQL_HOST"),
        "port": int(os.getenv("MYSQL_PORT", 3306)),
        "user": os.getenv("MYSQL_USER"),
        "password": os.getenv("MYSQL_PASSWORD"),
        "database": os.getenv("MYSQL_DATABASE"),
        "minsize": 5,  # 最小空闲连接
        "maxsize": 20,  # 最大连接数
        "autocommit": True
    }
    logging.info(f"MySQL 配置: {config}")
    mysql_pool = await asyncmy.create_pool(**config)
    _mysql_initialized = True


async def init_milvus_client():
    from pymilvus import AsyncMilvusClient
    global milvus_client, milvus_collection_name, _milvus_initialized
    config = {
        "uri": os.getenv("MILVUS_URI"),
        "token": os.getenv("MILVUS_TOKEN"),
        "collection_name": os.getenv("MILVUS_COLLECTION_NAME")
    }
    logging.info(f"Milvus 配置: {config}")
    milvus_client = AsyncMilvusClient(
        uri=config["uri"],
        token=config["token"]
    )
    milvus_collection_name = config["collection_name"]
    _milvus_initialized = True
    return milvus_client, milvus_collection_name


def get_system_prompt():
    with open(str(SYSTEM_PROMPT_FILE), 'r', encoding="utf-8") as f:
        content = f.read()
        # logging.info(f"系统提示词:{content}")
    return content


async def init_agent(model: str = "gpt-4o-mini", tools: list = [], new_checkpoint=None):
    from langgraph.checkpoint.memory import InMemorySaver
    from langchain.agents import create_agent
    from langchain_openai import ChatOpenAI

    global llm, _llm_initialized, agent, checkpointer
    if new_checkpoint is not None:
        checkpointer = new_checkpoint
    elif checkpointer is None:
        logging.info(f"{'会有检查点保存用户信息':=^50}")
        checkpointer = InMemorySaver()
    if llm is None:
        llm = ChatOpenAI(model=model, temperature=0)
        _llm_initialized = True

    if agent is None:
        agent = create_agent(
            model=llm,
            tools=tools,
            system_prompt=get_system_prompt(),
            checkpointer=checkpointer,
        )
        _agent_initialized = True
        logging.info(f"Agent 初始化完成，模型: {model}")
    else:
        logging.info(f"Agent 加载成功，模型: {model}")
    return agent  # 直接返回 agent


# Embedding 模型（单例复用）
def init_embedding_model(model: str = "BAAI/bge-m3") -> HuggingFaceEmbeddings:
    global embedding_model, _embedding_initialized
    if embedding_model is None:
        embedding_model = HuggingFaceEmbeddings(model_name=model)
        logging.info(f"Embedding 模型加载: {model}")
        _embedding_initialized = True
    return embedding_model


# 异步嵌入（直接调用模型）
async def get_embedding_data(data: List[str]) -> List[List[float]]:
    model = init_embedding_model()
    return await model.aembed_documents(data)  # 异步版本


def get_mcp_client():
    from langchain_mcp_adapters.client import MultiServerMCPClient
    client = MultiServerMCPClient(
        connections={
            "amap-maps": {
                "type": "streamable_http",
                "url": "https://mcp.api-inference.modelscope.net/ec7a7cd432fe46/mcp"
            }
        }
    )


# def get_checkpoint_saver():
#     from langgraph.checkpoint.sqlite import
# ==================== 新增：懒加载获取方法 ====================
# 新增：以下方法供其他模块使用，如果组件未初始化会自动初始化

async def get_redis_client():
    from redis.asyncio import Redis
    global redis_client, _redis_initialized
    if not _redis_initialized:
        logging.info("Redis客户端未初始化，正在自动初始化...")
        redis_client = Redis.from_url(os.getenv("REDIS_URL"), decode_responses=True)
        _redis_initialized = True
    return redis_client


async def get_mysql_pool():
    """获取MySQL连接池，如果未初始化则自动初始化"""
    global mysql_pool, _mysql_initialized
    if not _mysql_initialized:
        logging.info("MySQL连接池未初始化，正在自动初始化...")
        await init_mysql_pool()
    return mysql_pool


async def get_milvus_client():
    """获取Milvus客户端，如果未初始化则自动初始化"""
    global milvus_client, milvus_collection_name, _milvus_initialized
    if not _milvus_initialized:
        logging.info("Milvus客户端未初始化，正在自动初始化...")
        await init_milvus_client()
    return milvus_client, milvus_collection_name


def get_embedding_model(model: str = "BAAI/bge-m3"):
    """获取Embedding模型，如果未初始化则自动初始化"""
    global embedding_model, _embedding_initialized
    if not _embedding_initialized:
        logging.info("Embedding模型未初始化，正在自动初始化...")
        init_embedding_model(model)
    return embedding_model


def get_llm(model: str = "gpt-4o-mini"):
    """获取LLM实例，如果未初始化则自动初始化"""
    global llm, _llm_initialized
    if not _llm_initialized:
        logging.info("LLM实例未初始化，正在自动初始化...")
        from langchain_openai import ChatOpenAI
        llm = ChatOpenAI(model=model, temperature=0)
        _llm_initialized = True
    return llm


async def get_agent(model: str = "gpt-4o-mini", tools: list = [], checkpointer=None):
    """获取Agent，如果依赖的组件未初始化则自动初始化"""
    # 确保LLM已初始化
    get_llm(model)
    # 调用原有的init_agent函数
    return await init_agent(model, tools, checkpointer)


async def initialize_all():
    """一键初始化所有组件（可选）"""
    logging.info("开始初始化所有组件...")
    await get_mysql_pool()
    await get_milvus_client()
    get_embedding_model()
    get_llm()
    await get_redis_client()
    logging.info("所有组件初始化完成")

# ==================== 新增方法说明 ====================
# """
# 新增方法：
# 1. get_mysql_pool(): 异步方法，获取MySQL连接池，如果未初始化则自动初始化
# 2. get_milvus_client(): 异步方法，获取Milvus客户端，如果未初始化则自动初始化
# 3. get_embedding_model(): 同步方法，获取Embedding模型，如果未初始化则自动初始化
# 4. get_llm(): 同步方法，获取LLM实例，如果未初始化则自动初始化
# 5. get_agent(): 异步方法，获取Agent，如果依赖组件未初始化则自动初始化
# 6. initialize_all(): 异步方法，一键初始化所有组件（可选）
#
# 使用方式：
# 1. 在FastAPI的startup事件中调用initialize_all()一次性初始化所有组件
# 2. 或者直接在需要使用组件的地方调用对应的get_xxx()方法，会自动初始化
# 3. 原有的init_xxx()函数仍然可用，用于手动初始化

# @app.on_event("startup")
# async def startup_event():
#     await initialize_all()
# print(os.getenv("REDIS_URL"))
