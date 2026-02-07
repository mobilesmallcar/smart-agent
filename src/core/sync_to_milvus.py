from core.handle_data import search_main_dishes


def insert_data():
    # 获取数据库数据处理后的json格式
    json_result_data = search_main_dishes()


if __name__ == '__main__':
    insert_data()
