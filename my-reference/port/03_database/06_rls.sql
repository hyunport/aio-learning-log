-- Supabase Auth의 사용자 ID와 행의 user_id가 같을 때만 접근을 허용합니다.
ALTER TABLE conversations ENABLE ROW LEVEL SECURITY;

CREATE POLICY "users read own conversations"
ON conversations FOR SELECT
USING (auth.uid()::text = user_id);

CREATE POLICY "users create own conversations"
ON conversations FOR INSERT
WITH CHECK (auth.uid()::text = user_id);

CREATE POLICY "users update own conversations"
ON conversations FOR UPDATE
USING (auth.uid()::text = user_id)
WITH CHECK (auth.uid()::text = user_id);

CREATE POLICY "users delete own conversations"
ON conversations FOR DELETE
USING (auth.uid()::text = user_id);

