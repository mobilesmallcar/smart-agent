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