import logging

from configuration.entity import FaqItem
from configuration.config import FAQ_ITMES
from utils.connection import get_redis_client


async def load_faq_items_from_redis() -> list[FaqItem]:
    # 1、构建client 对象
    redis_client = await get_redis_client()
    pipeline = await redis_client.pipeline()

    # 2、从redis set 中获取到faq所对应的所有keys
    faq_keys = await redis_client.smembers("faq:all_items")

    # 3、加载faq_keys所对应的所有faq，每个faq，构造成FaqItem对象
    for faq_key in faq_keys:
        pipeline.hgetall(faq_key)

    all_faq_items = await pipeline.execute()
    print(all_faq_items)
    return [
        FaqItem(
            question=item["question"],
            answer=item["answer"]
        )
        for item in all_faq_items
    ]


async def sync_faq_items_to_redis():
    """
    将FAQ数据，导入到Redis中，用于后续查询
    """
    # 1、获取到client和pipeline对象
    from redis import Redis

    client = Redis.from_url("redis://localhost:6379", decode_responses=True)
    pipeline = client.pipeline()
    # 2、使用pipeline，将所有数据，批量写入到Redis的 hash map中，以及将所有的key，添加到一个set中
    # # 最后从scores里面取top_k个元素，所对应的question，然后展示在前端

    keys_list = []
    for faq_item in FAQ_ITMES:
        # 1、将数据写入到hash map中
        key = f"faq:items:{faq_item['id']}"
        pipeline.hset(
            name=key,
            mapping={
                "question": faq_item["question"],
                "answer": faq_item["answer"]
            }
        )

        # 2、将它的key添加到faq:items所对应的set当中
        keys_list.append(key)

    pipeline.sadd(
        "faq:all_items",
        *keys_list
    )
    # 3、执行pipeline
    result = pipeline.execute()

    all_faq_keys = client.smembers("faq:all_items")
    logging.info("所有的缓存键为:", all_faq_keys)
