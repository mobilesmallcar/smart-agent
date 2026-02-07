from core.handle_data import sync_milvus_data


async def sync_milvus():
    """
    同步mysql数据库到milvus
    :return:
    """
    await sync_milvus_data()


if __name__ == '__main__':
    import asyncio

    asyncio.run(sync_milvus())
