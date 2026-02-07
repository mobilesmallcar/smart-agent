from datetime import datetime
from decimal import Decimal

from configuration.config import key_name_mapping, ReservationItem, ReservationListResponse, MenuItem, \
    MenuListResponse, FAQResponse
from utils.connection import get_embedding_model, get_milvus_client, get_redis_client
from utils.milvus_service import async_build_milvus
from utils.mysql_service import get_main_dishes_data, insert_reservation_order, get_reserver_data, get_menu_data
from utils.redis_service import load_faq_items_from_redis, sync_faq_items_to_redis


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


def get_similarity_score(query: str, faq_question: str) -> float:
    """
    使用简单的字符串匹配算法，计算query和faq_question的相似度得分
    (备注：实际生产环境下，可以通过更复杂的算法，比如进行embedding再来计算余弦相似度等，来计算相似度得分)
    """
    """
        # 1、算法一：使用一个包：difflib.SequenceMatcher
        # 底层原理：递归地比较两个字符串的最长公共子序列
            # 例如： a = abcdef b = rtabcedgef
            # 第一步：找到这两个字符串里面最长的公共子序列：abc
            # 第二步：把a串切成三部分["","abc","def"] 把b串同样也切成三部分:["rt","abc","edgef"]
            # 第三步：分别比较a串和b串左侧和右侧的部分，再找出公共最长子序列，依此类推，直到找不到最长公共子序列
            # 第四步：计算得分：2*所有最长公共子序列的长度和 / (a的长度+b的长度)
            # 通过该算法，能够捕捉到query和faq_question之间的带位置信息的相似度
        # 该算法的问题：
            # 举例：query: 密码忘记了怎么办，question：忘记了密码怎么办 
            # 针对于这种基本包含的关键词一致，但是关键词的语序位置不一样的匹配，得分会偏低
    """
    from difflib import SequenceMatcher
    sequence_matcher = SequenceMatcher(None, query, faq_question)
    score = sequence_matcher.ratio()

    # 2、算法二：实现一个算法，只计算query包含的关键词/字和question包含的关键词/字，所构成一个词袋，之间的相似度。
    # 此处引入Jaccard相似度：Jaccard相似度用来计算两个集合之间的相似度
    # Jaccard相似度的定义： set a 和 set b 的交集的元素数量 / (set a 和 set b 的并集的数量)
    a = set(list(query))
    b = set(list(faq_question))
    jaccard_score = len(a.intersection(b)) / len(a.union(b))

    # 3、对这两个分数做一个加权
    return 0.6 * score + 0.4 * jaccard_score


async def build_reservation_order():
    reservation_orders = await get_reserver_data()
    item_list = []
    for result in reservation_orders:
        item = ReservationItem(
            id=result["id"],
            num_people=result["num_people"],
            num_children=result["num_children"],
            arrival_time=datetime.strftime(result["arrival_time"], "%Y-%m-%d %H:%M:%S"),
            seat_preference=result["seat_preference"],
            main_dish_preference=result["main_dish_preference"],
            other_comments=result["other_comments"],
            created_at=datetime.strftime(result["created_at"], "%Y-%m-%d %H:%M:%S"),
        )
        item_list.append(item)

    return ReservationListResponse(
        success=True,
        reservations=item_list,
        count=len(item_list),
        message="success"
    )


async def buil_faq_items(query, limit):
    limit = 1
    # 1、从redis中获取所有的faq 的数据
    faq_items = await load_faq_items_from_redis()
    # 2、将这些数据中的question和用户的query，进行比较，得到相似度得分
    scores_list = []
    for faq_item in faq_items:
        score = get_similarity_score(query, faq_item.question)
        scores_list.append((score, faq_item))
        # 此处可以根据实际情况，调整不同的阈值，来筛选出哪些question是和用户query相关的
        # 如果不配置阈值的，总能够得到一个结果
    # 3、将这些得分进行排序，得到最相似的前1条数据
    scores_list.sort(key=lambda x: x[0], reverse=True)

    top_k_items = scores_list[:limit]
    # 4、将这个结果，返回给前端
    return FAQResponse(
        success=True,
        query=query,
        suggestions=[faq_item for score, faq_item in top_k_items]
    )


async def build_menu_items():
    results = await get_menu_data()
    item_list = []
    for result in results:
        spice_levels = {0: "不辣", 1: "微辣", 2: "中辣", 3: "重辣"}
        spice_text = spice_levels.get(result["spice_level"], "未知")
        item = MenuItem(
            id=result["id"],
            dish_name=result["dish_name"],
            price=result["price"],
            formatted_price=f"¥{result['price']:.2f}",
            description=result["description"],
            category=result["category"],
            spice_level=result["spice_level"],
            spice_text=spice_text,
            flavor=result["flavor"],
            main_ingredients=result["main_ingredients"],
            cooking_method=result["cooking_method"],
            is_vegetarian=result["is_vegetarian"],
            allergens=result["allergens"],
            is_available=result["is_available"],
        )
        item_list.append(item)

    return MenuListResponse(
        success=True,
        menu_items=item_list,
        count=len(item_list),
        message="success"
    )


# 用于直接运行测试
if __name__ == "__main__":
    import asyncio


    # 运行测试
    # asyncio.run(sync_milvus_data())
    async def clear_and_sync():
        client = await get_redis_client()
        await client.flushdb()
        print("当前数据库已清空")

        await sync_faq_items_to_redis()
        print("FAQ 数据同步完成")


    asyncio.run(clear_and_sync())
