from typing import Optional, List

from pydantic import BaseModel, Field


class FaqItem(BaseModel):
    question: str
    answer: str

class FAQResponse(BaseModel):
    success:bool
    query:str
    # 针对于用户的一个query，需要给到前端多个faq，
    suggestions:list[FaqItem]

class ReservationItem(BaseModel):
    id: int
    num_people: int
    num_children: int
    arrival_time: Optional[str] = None
    seat_preference: Optional[str] = None
    main_dish_preference: Optional[str] = None
    other_comments: Optional[str] = None
    created_at: Optional[str] = None

class ReservationListResponse(BaseModel):
    success: bool
    reservations: List[ReservationItem]
    count: int
    message: str


class ReservationToolArgsInfo(BaseModel):
    num_people: int = Field(description="预约的总人数")
    num_children: int = Field(description="预约的0-2岁儿童人数")
    arrival_time: str = Field(description="预约的到达时间,格式：YYYY-MM-DD HH")
    seat_preference: str = Field(description="预约的座位偏好，当用户没有特殊需求时，传递空字符串即可")
    main_dish_preference: str = Field(description="预约的主菜偏好，当用户没有特殊需求时，传递空字符串即可")
    comment: str = Field(description="预约的其他备注，当用户没有特殊需求时，传递空字符串即可")

class MenuItem(BaseModel):
    id:int
    dish_name:str
    price:float
    formatted_price:str # 格式化后的价格，例如：¥12.50
    description:str
    category:str
    spice_level:int
    spice_text:str
    flavor:str
    main_ingredients:str
    cooking_method:str
    is_vegetarian:bool
    allergens:str
    is_available:bool

# 定义菜品列表响应模型
class MenuListResponse(BaseModel):
    """菜品列表响应"""
    success: bool
    menu_items: List[MenuItem] # 菜品列表
    count: int # 菜品数
    message: str # 响应消息提示