import pymysql
from utils.connection import get_mysql_config


def execute_sql(sql, values=None):
    with pymysql.connect(**get_mysql_config()) as conn:
        with conn.cursor(pymysql.cursors.DictCursor) as cursor:
            if values:
                cursor.execute(sql, values)
                conn.commit()
            else:
                cursor.execute(sql)
                rows = cursor.fetchall()
                return rows


def get_main_dishes_data():
    sql = """
          SELECT id,
                 dish_name,
                 price,
                 description,
                 category,
                 spice_level,
                 flavor,
                 main_ingredients,
                 cooking_method,
                 is_vegetarian,
                 allergens
          FROM menu_items
          WHERE is_featured = 1
          """
    rows = execute_sql(sql)
    return rows


def insert_reservation_order(num_people,
                             num_children,
                             arrival_time,
                             seat_preference,
                             main_dish_preference,
                             comment):
    sql = """
          INSERT INTO reservation_order
          (num_people, num_children, arrival_time, seat_preference, main_dish_preference, other_comments)
          VALUES (%s, %s, %s, %s, %s, %s) \
          """

    # 按字段顺序传入值（最简单、最常用）
    values = (
        num_people,
        num_children,
        arrival_time,
        seat_preference,
        main_dish_preference,
        comment,
    )
    execute_sql(sql, values)
    # return rows
