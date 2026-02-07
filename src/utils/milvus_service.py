import logging
from typing import List

from pymilvus import MilvusClient, IndexType, DataType

from utils.connection import get_milvus_client, get_embedding_model


def _build_milvus_schema():
    schema = MilvusClient.create_schema(
        auto_id=True
    ).add_field(
        field_name="id",
        datatype=DataType.INT64,
        is_primary=True,
    ).add_field(
        field_name="vector",
        datatype=DataType.FLOAT_VECTOR,
        dim=1024
    ).add_field(
        field_name="text",
        datatype=DataType.VARCHAR,
        max_length=1500
    )
    return schema


def _build_milvus_index():
    index_params = MilvusClient.prepare_index_params()

    # L2: 0 , COSINE: 1
    index_params.add_index(
        field_name="vector",
        index_type=str(IndexType.HNSW),
        metric_type="L2"
    )
    return index_params


async def async_build_milvus(mysql_jsons: List[str]):
    """
        异步构建 Milvus 集合并插入数据（用于初始化向量库）

        :param mysql_jsons: List[str]，需要向量化并存储的文本列表
                            （例如 [dish["description"] for dish in mysql_rows]
                             或 f"{dish['dish_name']}: {dish['description']}" 等组合文本）
        :return: 插入结果
    """
    client, collection_name = await get_milvus_client()
    logging.info(f"开始构建 Milvus 集合: {collection_name}，数据量: {len(mysql_jsons)}")

    # 1. 如果已存在，删除旧集合（初始化时常用，生产慎用）
    if await client.has_collection(collection_name):
        logging.info(f"删除已存在的集合: {collection_name}")
        await client.drop_collection(collection_name)

    # 获取schema和index
    schema = _build_milvus_schema()
    index_params = _build_milvus_index()
    await client.create_collection(
        collection_name=collection_name,
        schema=schema,
        index_params=index_params
    )
    logging.info("开始向量化...")
    try:
        vectors = await get_embedding_model().aembed_documents(mysql_jsons)
    except (AttributeError, NotImplementedError):
        # 如果不支持异步，降级到同步（使用 run_in_executor 避免阻塞）
        logging.warning("模型不支持异步嵌入，使用线程池执行同步计算")
        import asyncio
        loop = asyncio.get_event_loop()
        vectors = await loop.run_in_executor(
            None,
            get_embedding_model().embed_documents,
            mysql_jsons
        )
    # vectors = await get_embedding_model().aembed_documents(mysql_jsons)

    # 6. 准备插入数据
    data = [
        {"vector": vector, "text": text}
        for vector, text in zip(vectors, mysql_jsons)
    ]

    # 7. 插入数据
    res = await client.insert(
        collection_name=collection_name,
        data=data
    )
    logging.info(f"数据插入完成: {res}")

    # 8. （推荐）加载集合，使其可搜索（不 load 的话搜索会报错）
    await client.load_collection(collection_name=collection_name)
    logging.info(f"集合 {collection_name} 已加载，可搜索")

    return res

# def build_milvus(mysql_jsons):
#     """
#     使用
#     :return:
#     """
#     # 1.获取数据
#     print("获取到数据", len(mysql_jsons))
#     print(mysql_jsons)
#     # 2.获取客户端和集合名称
#     client, collections_name = _build_milvus_client()
#     if client.has_collection(collection_name=collections_name):
#         client.drop_collection(collection_name=collections_name)
#     # 3、创建collection
#     # 获取schema和index
#     schema = _build_milvus_schema()
#     index_params = _build_milvus_index()
#
#     res = client.create_collection(
#         collection_name=collections_name,
#         schema=schema,
#         index_params=index_params
#     )
#     # 3、使用embedding模型对menu_items数据进行向量化
#     embedding_model = get_embedding_model()
#     vector_list = embedding_model.embed_documents(mysql_jsons)
#
#     # 4、向milvus中插入数据
#     insert_data = []
#     for vector, mysql_json in zip(vector_list, mysql_jsons):
#         insert_data.append(
#             {
#                 "vector": vector,
#                 "text": mysql_json
#             }
#         )
#     res = client.insert(collections_name, insert_data)
#     print(res)
