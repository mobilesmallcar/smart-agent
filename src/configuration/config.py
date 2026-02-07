from pathlib import Path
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

from pydantic import BaseModel,Field

class ReservationToolArgsInfo(BaseModel):
    num_people:int = Field(description="预约的总人数")
    num_children:int = Field(description="预约的0-2岁儿童人数")
    arrival_time:str = Field(description="预约的到达时间,格式：YYYY-MM-DD HH")
    seat_preference:str = Field(description="预约的座位偏好，当用户没有特殊需求时，传递空字符串即可")
    main_dish_preference:str = Field(description="预约的主菜偏好，当用户没有特殊需求时，传递空字符串即可")
    comment:str = Field(description="预约的其他备注，当用户没有特殊需求时，传递空字符串即可")