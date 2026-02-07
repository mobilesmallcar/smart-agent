from pathlib import Path
from typing import Optional, List

import dotenv

# 加载环境变量
dotenv.load_dotenv()
# 项目根目录
ROOT_PATH = Path(__file__).parent.parent.parent

# 设置提示词路径
DATA_RAW_PATH = ROOT_PATH / 'data' / 'raw'
SYSTEM_PROMPT_FILE = DATA_RAW_PATH / 'system_prompt.txt'

# 数据库名称映射
key_name_mapping = {
    "id": "菜系id",
    "dish_name": "主菜名称",
    "price": "价格",
    "description": "描述",
    "category": "分类",
    "spice_level": " 辣度等级",
    "flavor": "口味",
    "main_ingredients": "主要食材",
    "cooking_method": "烹饪方法",
    "is_vegetarian": "是否为素食",
    "allergens": "过敏信息"
}
FAQ_ITMES = [
    {
        "id": "address",
        "question": "地址是什么",
        "answer": "北京市东城区东四十二条3号"
    },
    {
        "id": "phone",
        "question": "大堂电话是什么",
        "answer": "我们的电话是010-87621252，欢迎您联系"
    },
    {
        "id": "work_time",
        "question": "营业时间是什么时候",
        "answer": "我们的营业时间是：周日至周四：早10点至晚21点，周五周六：早10点至晚23点。欢迎您来哦🙂"
    }
]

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