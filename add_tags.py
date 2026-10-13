"""批量给新闻打 AI 标签"""
import os
import pymysql
import httpx
import time

# 从环境变量读密钥
DEEPSEEK_URL = os.getenv('DEEPSEEK_API_URL', 'https://api.deepseek.com/v1/chat/completions')
DEEPSEEK_KEY = os.getenv('DEEPSEEK_API_KEY', '')

conn = pymysql.connect(host='localhost', user='root', password='root', db='news_app', charset='utf8mb4')
cur = conn.cursor()

# 1. 加 tags 字段（如果不存在）
cur.execute("SHOW COLUMNS FROM news LIKE 'tags'")
if not cur.fetchone():
    cur.execute("ALTER TABLE news ADD COLUMN tags VARCHAR(200) DEFAULT '' COMMENT 'AI标签'")
    conn.commit()
    print('tags字段已添加')
else:
    print('tags字段已存在')

# 2. 查还没打标签的新闻
cur.execute("SELECT id, title, description FROM news WHERE tags = '' OR tags IS NULL")
rows = cur.fetchall()
print(f'待打标签新闻: {len(rows)} 条')

if not rows:
    print('全部打完了')
    exit()

# 3. 调 DeepSeek 批量打标签
for news_id, title, desc in rows:
    prompt = f'''给下面这条新闻打3个简短标签（2-4个字），只返回标签，用逗号分隔，不要解释。
标题：{title}
摘要：{desc}

示例输出：经济,政策,民生'''
    
    try:
        with httpx.Client(timeout=15.0) as client:
            resp = client.post(DEEPSEEK_URL, 
                headers={'Authorization': f'Bearer {DEEPSEEK_KEY}', 'Content-Type': 'application/json'},
                json={
                    'model': 'deepseek-chat',
                    'messages': [{'role': 'user', 'content': prompt}],
                    'temperature': 0.3
                })
            data = resp.json()
            tags = data['choices'][0]['message']['content'].strip()
            # 清理一下，去掉换行和多余空格
            tags = tags.replace('\n', '').replace('，', ',').strip()
            print(f'[{news_id}] {title[:20]}... -> {tags}')
            
            cur.execute('UPDATE news SET tags = %s WHERE id = %s', (tags, news_id))
            conn.commit()
            time.sleep(0.3)  # 避免请求太快
    except Exception as e:
        print(f'[{news_id}] 失败: {e}')

print('全部完成')
cur.close()
conn.close()
