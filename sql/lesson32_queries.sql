-- 第三十二课：仅在项目专用 learnmate / learnmate_test 数据库练习。
-- 表由 learnmate.storage.Base.metadata.create_all 创建。
-- 所有应用 SQL 均通过 SQLAlchemy 参数绑定，不拼接用户输入。

-- 聚合：按主题统计，按累计时长排序。
SELECT topic, COUNT(*) AS record_count, SUM(minutes) AS total_minutes
FROM records GROUP BY topic ORDER BY total_minutes DESC;

-- 连接：会话与消息的对应关系，保留暂时没有消息的会话。
SELECT s.id, s.title, COUNT(m.id) AS message_count
FROM sessions AS s LEFT JOIN messages AS m ON m.session_id = s.id
GROUP BY s.id, s.title;

-- 复合索引匹配：消息表建立了 (session_id, created_at) 索引。
EXPLAIN SELECT * FROM messages
WHERE session_id = '替换为真实会话编号' ORDER BY created_at;

-- 事务概念：失败时执行 ROLLBACK，避免半次写入。
START TRANSACTION;
SELECT id, status FROM actions WHERE id = '替换为动作编号' FOR UPDATE;
-- 在同一事务中检查状态、写学习记录、更新动作状态。
ROLLBACK;

-- 这里只列出查询练习，不执行 DROP、TRUNCATE 或全表 DELETE。
