"""
定义后端的所有的接口
"""
import logging
from typing import Optional, List

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s'
)
# 1、导入FastAPI
from fastapi import FastAPI
from pydantic import BaseModel

from configuration.entity import ReservationListResponse, MenuListResponse, FAQResponse
from core.langchain_assitant import assistant_query, get_reservation_order, get_faq_items, get_menu_items
# 引入StreamingResponse，用于发送事件流：EventStream
from starlette.responses import StreamingResponse

# 2、创建一个application 简称app
app = FastAPI()


# 3、配置app的路由映射函数：每一个端点所对应的处理函数

class ChatRequest(BaseModel):
    query: str


# 3.1 配置/chat接口
@app.post("/chat")
async def chat_endpoint(request: ChatRequest):
    """
    处理/chat接口的POST请求
    :param request: 包含用户查询的ChatRequest对象
    """
    query = request.query

    # return {"response":assistant_query(query)}
    return StreamingResponse(
        assistant_query(query),  # 传入一个异步生成器，用于逐块发送响应
        media_type="text/event-stream"  # HTTP规范里面定义的事件媒体类型
    )


@app.get("/reservation/list", response_model=ReservationListResponse)
async def reservation_list():
    return await get_reservation_order()


@app.get("/faq/suggest", response_model=FAQResponse)
async def faq_endpoint(query: str, limit: int = 1):
    return await get_faq_items(query, limit)


@app.get("/menu/list", response_model=MenuListResponse)
async def menu_list():
    return await get_menu_items()
