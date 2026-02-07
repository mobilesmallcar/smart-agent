from langchain_core.tools import tool
from utils.connection import *
from core.handle_data import search_main_dishes, search_similar_dishes, reservation_order


@tool
async def tool_search_main_dishes():
    """
    用来搜索餐厅当中的主菜
    """
    result = await search_main_dishes(to='json')
    return result


@tool
async def user_flavor_search(user_query: str):
    """
    基于用户的口味，来去查找相关的菜品
    """
    # 1、构建用户query的向量
    result = await search_similar_dishes(user_query)
    return result


@tool(args_schema=ReservationToolArgsInfo)
async def make_reservation(num_people: int, num_children: int, arrival_time: str, seat_preference: str,
                           main_dish_preference: str, comment: str):
    """
    用来进行餐厅预定的工具：
    通过MySQL向数据库当中写入数据
    """
    await reservation_order(num_people, num_children, arrival_time, seat_preference, main_dish_preference, comment)
    return "预订成功"


async def create_agent():
    return await get_agent(tools=[tool_search_main_dishes, user_flavor_search, make_reservation])


async def async_test_all():
    """异步测试所有功能"""
    print(f"{'测试获取菜品':*^50}")
    res = await search_main_dishes()
    print("测试一下返回格式[json]获取到的菜系:", *res, f"获取到的数据有:{len(res)}", sep='\n')

    print(f"{'测试获取用户问题':*^50}")
    res = await search_similar_dishes("有什么鱼")
    print("对于用户问题，返回结果为:\n", '\n'.join(res[0].split('\\n')))

    print(f"{'测试进行预订':*^50}")
    agent = await create_agent()
    res = agent.invoke({"num_people": 2, "num_children": 1, "arrival_time": "2026-02-14 18", "seat_preference": "",
                        "main_dish_preference": "", "comment": ""})
    print(res)


if __name__ == '__main__':
    import asyncio

    asyncio.run(async_test_all())
