import os

from configuration.config import *
from langchain_core.tools import tool
import pymysql
from utils.connection import *
from core.handle_data import search_main_dishes, search_similar_dishes, reservation_order
from utils.mysql_service import insert_reservation_order


@tool
def tool_search_main_dishes():
    """
    用来搜索餐厅当中的主菜
    """
    result = search_main_dishes(to='json')
    return result


@tool
def user_flavor_search(user_query: str):
    """
    基于用户的口味，来去查找相关的菜品
    """
    # 1、构建用户query的向量
    result = search_similar_dishes(user_query)
    return result


@tool(args_schema=ReservationToolArgsInfo)
def make_reservation(num_people: int, num_children: int, arrival_time: str, seat_preference: str,
                     main_dish_preference: str, comment: str):
    """
    用来进行餐厅预定的工具：
    通过MySQL向数据库当中写入数据
    """
    reservation_order(num_people, num_children, arrival_time, seat_preference, main_dish_preference, comment)
    return "预订成功"


async def create_agent():
    agent = get_agent(
        model="gpt-4o-mini",
        tools=[tool_search_main_dishes, user_flavor_search]
    )


if __name__ == '__main__':
    # num_people:int,num_children:int,arrival_time:str,seat_preference:str,main_dish_preference:str,comment:str
    res = make_reservation.invoke(
        {"num_people": 2, "num_children": 1, "arrival_time": "2024-01-01 18", "seat_preference": "",
         "main_dish_preference": "", "comment": ""})
    print(res)

if __name__ == '__main__':
    # search_main_dishes()
    search_similar_dishes("有什么菜")
