import pymysql
conn = pymysql.connect(host='localhost', user='root', password='root', db='news_app', charset='utf8mb4')
cur = conn.cursor()
cur.execute("SELECT COUNT(*) FROM news WHERE tags != '' AND tags IS NOT NULL")
print('已有标签:', cur.fetchone()[0], '条')
cur.execute("SELECT COUNT(*) FROM news")
print('总数:', cur.fetchone()[0], '条')
cur.execute("SELECT id, title, tags FROM news WHERE tags != '' LIMIT 10")
for row in cur.fetchall():
    print(row)
cur.close()
conn.close()
