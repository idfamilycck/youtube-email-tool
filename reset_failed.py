import database
database.init_db()
conn = database.get_conn()
conn.execute("UPDATE channels SET status='pending' WHERE status='failed'")
conn.commit()
conn.close()
print("실패 채널 -> pending 초기화 완료")
