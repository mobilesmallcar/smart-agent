from utils.connection import get_mysql_pool
import asyncmy


async def execute_sql(sql: str, values=None, fetch: bool = True):
    """
    fetch=True 时返回查询结果，False 时仅执行（INSERT/UPDATE 等）
    """
    mysql_pool = await get_mysql_pool()
    async with mysql_pool.acquire() as conn:  # 从池子借连接，用完自动归还
        async with conn.cursor(asyncmy.cursors.DictCursor) as cursor:
            if values:
                await cursor.execute(sql, values)
            else:
                await cursor.execute(sql)

            if fetch:
                return await cursor.fetchall()
            else:
                await conn.commit()  # INSERT/UPDATE 需要 commit
                return None


async def get_main_dishes_data():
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
    return await execute_sql(sql, fetch=True)


async def insert_reservation_order(
        num_people, num_children, arrival_time,
        seat_preference, main_dish_preference, comment
):
    sql = """
          INSERT INTO reservation_order
          (num_people, num_children, arrival_time, seat_preference,
           main_dish_preference, other_comments)
          VALUES (%s, %s, %s, %s, %s, %s)
          """
    values = (
        num_people, num_children, arrival_time,
        seat_preference, main_dish_preference, comment
    )
    await execute_sql(sql, values, fetch=False)


async def get_reserver_data():
    sql = """
          select id,
                 num_people,
                 num_children,
                 arrival_time,
                 seat_preference,
                 main_dish_preference,
                 other_comments,
                 created_at
          from reservation_order \
          """
    return await execute_sql(sql, fetch=True)


async def get_menu_data():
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
                 allergens,
                 is_available
          FROM menu_items
          WHERE is_available = 1
          ORDER BY category, dish_name
          """
    return await execute_sql(sql, fetch=True)