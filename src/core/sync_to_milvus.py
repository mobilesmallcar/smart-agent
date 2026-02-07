from core.handle_data import sync_milvus_data


def sync_milvus():
    """
    同步mysql数据库到milvus
    :return:
    """
    sync_milvus_data()


if __name__ == '__main__':
    sync_milvus()
