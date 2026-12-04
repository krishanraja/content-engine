# plan-week reads the AI observatory's trends on its own key

Status: `read_ai_trends` (scripts/post-pack/trend_tie.py) now calls Control Center's read-only `GET /api/trends/content-engine` on ENGINE_OPERATOR_TOKEN and keeps momentum and counts only through `ai_trends_counts`. No key, a refusal or an unreachable route answers not_read with the reason; a growth engine's directive is never fetched. The route ships in control-center #1084.
Next: After control-center #1084 deploys, confirm the Sunday ideas run's gather shows ai_trends status ok.
North Star check (2026-12-04): holds.
