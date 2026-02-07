import logging
from typing import List

import pymysql
import os
from configuration.config import *


def get_mysql_config():
    result = {
        "host": os.getenv("MYSQL_HOST"),
        "port": int(os.getenv("MYSQL_PORT", 3306)),
        "user": os.getenv("MYSQL_USER"),
        "password": os.getenv("MYSQL_PASSWORD"),
        "database": os.getenv("MYSQL_DATABASE")
    }
    print(f"mysql连接:{result}")
    return result


def _get_milvus_config():
    result = {
        "uri": os.getenv("MILVUS_URI"),
        "token": os.getenv("MILVUS_TOKEN"),
        "collection_name": os.getenv("MILVUS_COLLECTION_NAME")
    }
    print(f"milvus连接:{result}")
    return result


def get_milvus_client():
    from pymilvus import MilvusClient
    milvus_config = _get_milvus_config()
    client = MilvusClient(
        uri=milvus_config['uri'],
        token=milvus_config['token']
    )
    return client, milvus_config['collection_name']


def get_system_prompt():
    with open(str(SYSTEM_PROMPT_FILE)) as f:
        content = f.read()
        print(f"系统提示词:{content}")
    return content


def get_redis_config():
    pass


def get_agent(model="gpt-4o-mini", tools: list = []):
    from langchain.agents import create_agent
    from langchain_openai import ChatOpenAI

    model = ChatOpenAI(model=model)

    agent = create_agent(
        model=model,
        tools=tools,
        system_prompt=get_system_prompt()
    )


def get_embedding_model(model="BAAI/bge-m3"):
    from langchain_huggingface import HuggingFaceEmbeddings
    embedding_model = HuggingFaceEmbeddings(
        model=model
    )
    return embedding_model


def get_embedding_data(model="BAAI/bge-m3", data: List[str] = []):
    from langchain_huggingface import HuggingFaceEmbeddings
    embedding_model = HuggingFaceEmbeddings(
        model="BAAI/bge-m3"
    )
    return embedding_model.embed_documents(data)


def get_mcp_client():
    from langchain_mcp_adapters.client import MultiServerMCPClient
    client = MultiServerMCPClient(
        connections={
            ''
        }
    )
# def get_checkpoint_saver():
#     from langgraph.checkpoint.sqlite import
