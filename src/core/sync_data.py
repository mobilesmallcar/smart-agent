import logging

from core.handle_data import sync_milvus_data, sync_faq_data
from utils.connection import get_redis_client
from utils.redis_service import sync_faq_items_to_redis


async def sync_milvus():
    """
    同步mysql数据库到milvus
    :return:
    """
    await sync_milvus_data()


async def sync_redis():
    """
    同步FAQ数据到redis
    :return:
    """
    client = await get_redis_client()
    await client.flushdb()
    logging.info("当前数据库已清空")

    await sync_faq_data()
    logging.info("FAQ 数据同步完成")


# 用于直接运行测试
if __name__ == "__main__":
    import asyncio

    # 运行测试
    asyncio.run(sync_milvus())

    asyncio.run(sync_redis())
