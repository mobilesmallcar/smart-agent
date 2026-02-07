from decimal import Decimal

from configuration.config import key_name_mapping
from utils.connection import get_embedding_model, get_milvus_client
from utils.milvus_service import async_build_milvus
from utils.mysql_service import get_main_dishes_data, insert_reservation_order


async def search_main_dishes(to='json'):
    """
        查找当前餐厅当中的特色主打主菜，不包含所有菜系，仅包含特色主菜
            return :
                dict:
                    id->主菜的ID
                    dish_name->主菜的名称
                    flavor->主菜的口味
                    price->主菜的价格
                    category->主菜的分类
                    description->主菜的描述
      """
    # 获取数据库数据
    rows = await get_main_dishes_data()
    print("rows", rows)

    menu_items = []
    for item in rows:
        if to == 'json':
            menu_item = {}
            for key, value in item.items():
                menu_item[key_name_mapping[key]] = value
            menu_items.append(menu_item)
        elif to == 'str':
            new_result = ""
            for key, value in item.items():
                if type(value) == Decimal:
                    value = float(value)
                new_result += f"{key_name_mapping[key]}: {value}\n"
            menu_items.append(new_result)
        else:
            raise ValueError("to参数错误")
    return menu_items


async def search_similar_dishes(user_query: str):
    """
    基于用户的口味，来去查找相关的菜品
    """
    # 1、构建用户query的向量
    print("客户问到:", user_query)
    embeddings = get_embedding_model()
    query_vector = embeddings.embed_query(user_query)

    # 2、连接milvus，进行向量搜索
    client, collection_name = await get_milvus_client()

    # 3、进行向量搜索
    search_res = await client.search(
        collection_name=collection_name,
        data=[query_vector],
        anns_field="vector",
        output_fields=["text"],
        limit=1
    )
    print("当前查找结果为：", search_res)
    # data: [[{'id': 464106178340458506, 'distance': 0.9028173685073853, 'entity': {'text'}}]]
    # 4、解析搜索结果
    if search_res:
        all_results = search_res[0]
        # all_results: 列表
        final_result = []

        for item in all_results:
            item_str = item["entity"]['text']
            final_result.append(item_str)

        return final_result
    else:
        return "在当前库里面没有找到和用户喜好相关的菜品"


async def reservation_order(
        num_people,
        num_children,
        arrival_time,
        seat_preference,
        main_dish_preference,
        comment
):
    await insert_reservation_order(num_people,
                                   num_children,
                                   arrival_time,
                                   seat_preference,
                                   main_dish_preference,
                                   comment)
    # print("预定成功")


async def sync_milvus_data():
    mysql_data = await search_main_dishes(to='str')
    await async_build_milvus(mysql_data)


# 用于直接运行测试
if __name__ == "__main__":
    import asyncio

    # 运行测试
    asyncio.run(sync_milvus_data())
