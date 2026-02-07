from pymilvus import MilvusClient, IndexType, DataType
from utils.connection import get_milvus_config, get_embedding_model, get_milvus_client
from utils.mysql_service import get_main_dishes_data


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


def _build_milvus_client():
    milvus_config = get_milvus_config()
    client = get_milvus_client()
    collections_name = milvus_config['collection_name']
    return client, collections_name


def build_milvus(mysql_jsons):
    """
    使用
    :return:
    """
    # 1.获取数据
    print("获取到数据", len(mysql_jsons))
    print(mysql_jsons)
    # 2.获取客户端和集合名称
    client, collections_name = _build_milvus_client()
    if client.has_collection(collection_name=collections_name):
        client.drop_collection(collection_name=collections_name)
    # 3、创建collection
    # 获取schema和index
    schema = _build_milvus_schema()
    index_params = _build_milvus_index()

    res = client.create_collection(
        collection_name=collections_name,
        schema=schema,
        index_params=index_params
    )
    # 3、使用embedding模型对menu_items数据进行向量化
    embedding_model = get_embedding_model()
    vector_list = embedding_model.embed_documents(mysql_jsons)

    # 4、向milvus中插入数据
    insert_data = []
    for vector, mysql_json in zip(vector_list, mysql_jsons):
        insert_data.append(
            {
                "vector": vector,
                "text": mysql_json
            }
        )
    res = client.insert(collections_name, insert_data)
    print(res)
