import logging

from langchain_core.tools import tool
from langgraph.checkpoint.sqlite import SqliteSaver
from torch.utils.checkpoint import checkpoint

from configuration.entity import ReservationToolArgsInfo
from utils.connection import *
from core.handle_data import search_main_dishes, search_similar_dishes, reservation_order, load_faq_items_from_redis, \
    get_similarity_score, build_reservation_order, build_menu_items, build_faq_items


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
    try:
        await reservation_order(num_people, num_children, arrival_time, seat_preference, main_dish_preference, comment)
        logging.info("预定成功")
    except Exception as e:
        logging.error(f"预定失败: {e}")
        # 可以选择重新抛出异常
        raise


async def assistant_query(user_query: str):
    """
        接收来自前端的用户query，使用agent进行回复
    """
    from datetime import datetime
    from langchain.messages import ToolMessage
    # 1.获取agent
    agent = await create_agent()
    # 2.给agent一个时间提示词
    current_date = datetime.now().strftime("%Y-%m-%d")
    day_of_week = datetime.now().weekday() + 1
    time_system_prompt = {"role": "system", "content": f"当前日期为：{current_date}，当前是周{day_of_week}"}

    # 3.config 用户信息
    config = {"configurable": {"thread_id": 123}}

    prompt = {'messages': [time_system_prompt, {'role': 'user', 'content': user_query}]}
    logging.info(f"用户输入之后构建的prompt为: {prompt}")
    # 4.调用agent进行回复
    async for chunk in agent.astream(
            prompt,
            config=config,
            stream_mode="messages"
    ):
        import json
        if len(chunk) > 2:
            logging.error(f"有大于2的chunk,size为:{len(chunk)}")
        # print(chunk)
        # logging.info(chunk)
        # logging.info("==============",chunk[0])
        message = chunk[0]
        if isinstance(message, ToolMessage):
            # 工具消息 - 表示工具调用结果
            logging.info(f"{'工具调用开始':=^50}")
            # 可以返回工具调用结果给前端
            payload = {
                "content": f"工具调用完成: {message.name if hasattr(message, 'name') else '未知工具'}",
                "type": "tool_result",
                "tool_name": getattr(message, 'name', 'unknown'),
                "tool_result": message.content[:200]  # 截断以避免过大
            }
            yield f'data: {json.dumps(payload, ensure_ascii=False)}\n\n'
        else:
            # user = chunk[1]['thread_id']
            # logging.info("当前用户的id为：", user)
            # 这个message 需要通过什么方式，给到谁：需要通过接口的方式，给到前端，然后让前端去展示？
            # SSE: Server-Sent Events
            # SSE的数据结构：data: {"type":"token","content":"你好"}\n\n
            # 快速地将这个方法产出的token，给到后端接口，让后端接口去输出给前端

            payload = {"content": message.content, "type": "token"}
            payload_str = json.dumps(payload, ensure_ascii=False)
            yield f'data: {payload_str}\n\n'


async def get_reservation_order():
    return await build_reservation_order()


async def get_menu_items():
    return await build_menu_items()


async def get_faq_items(query: str, limit: int = 1):
    return await build_faq_items(query, limit)


# (AIMessageChunk(content='', ),
#  {'thread_id': 123,
#   'langgraph_step': 1,
#   'langgraph_node': 'model',
#   'langgraph_triggers': ('branch:to:model',),
#   'langgraph_path': ('__pregel_pull', 'model'),
#   'langgraph_checkpoint_ns': 'model:bceb8f5d-db62-51ce-f661-1d2200ba1966',
#   'checkpoint_ns': 'model:bceb8f5d-db62-51ce-f661-1d2200ba1966', 'ls_provider': 'openai',
#   'ls_model_name': 'gpt-4o-mini', 'ls_model_type': 'chat', 'ls_temperature': 0.0}
#  )


# ==========================以下代码是测试用==================================
async def create_agent():
    from langchain_mcp_adapters.client import MultiServerMCPClient
    import sqlite3
    # from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
    client = MultiServerMCPClient(
        connections={
            "amap_map": {
                "transport": "sse",
                "url": "https://mcp.api-inference.modelscope.net/ccaef2a2308042/sse"
            }
        }
    )
    # checkpointer = AsyncSqliteSaver(conn=sqlite3.connect("./chekpoint.db", check_same_thread=False))
    mcp_tools = await client.get_tools()
    return await get_agent(tools=[tool_search_main_dishes, user_flavor_search, make_reservation] + mcp_tools)


async def test_agent():
    agent = await create_agent()
    config = {"configurable": {"thread_id": "123"}}
    res = await agent.ainvoke({"messages": [{"role": "user", "content": "您能为我做些什么?"}]}, config=config)
    # res = await agent.ainvoke({"messages": [{"role": "user", "content": "我刚才问你什么？"}]}, config=config)

    print(res["messages"][-1].content)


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


    # asyncio.run(async_test_all())
    # asyncio.run(test_agent())
    async def test_stream():
        print("开始流式输出:")
        async for chunk in assistant_query('你能为我做些什么?'):
            print(chunk.strip())


    asyncio.run(test_stream())
