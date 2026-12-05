# 雕迹 · 木刻活字格边正反拓印纠位

越纸书坊有一名藏品主管与三名木刻技师。原牌号、原木匣和拓印样张分别登记于 `活字原件上架.csv`、启封簿和纸袋。样张若倒置靠眼判断、启封缺双签或拿错木牌会影响同一框的复印。雕迹保存原木匣封号、格痕样张、双角色启封证据及同牌复拓，供工坊确认纠位。演示格痕和标签全为合成。

## 启动

```bash
cp .env.example .env
docker compose up -d --build --wait
docker compose exec -T backend python -m scripts.seed_demo
curl -fsS http://localhost:18637/health
```

网关 18637、API 19637、数据库 18137。OpenAPI 在 `/openapi.json`。Nginx、FastAPI、Python worker、PostgreSQL、Redis 五服务。业务模块在 `backend/domain/`，表约束在 `backend/migrations/`。本地安装后端 requirements，设置 `PROJECT_ID`、`DATABASE_URL`、`REDIS_URL` 与 `JWT_SECRET`，启动 `uvicorn main:app`、`python -m core.queue_worker`。MIT License。

登录 `/auth/login`。主管 `admin / admin-wangxu-demo` 维护基准与见证，技师 `operator / operator-wangxu-demo` 录拓印及实际归位，观察员 `viewer / viewer-wangxu-demo` 查证据。seed 有一只蜡封匣、两框实物牌和 36 个格缘与墨面对照。

## 工坊演练

1. 08:50 核对 `FRAME-YUE-A` 的 `PLATE-YA` 与 `CHEST-YUE`。
2. 09:00 录初拓样张的格痕、墨面对比及样袋条码。
3. 09:15 提交方向判断，重复操作回读同一个已保存结果。
4. 09:30 用 `WAX-YUE-01` 申实际启封，单一见证时无法办理旋框。
5. 09:45 追加第二角色启封确认，技师以原牌登记调整。
6. 10:10 同牌重新拓样，错牌或调整前的旧拓纸不接受。
7. 10:20 主管确认正面证据足够后锁定方向，观察员可追溯两次拓印与双签。

模型以 2–4 字符 n-gram TF-IDF 加有符号墨面不平衡拟合逻辑回归。每类至少八例，保存类别概率、词项数和训练摘要。初拓倒置及复拓正置各需概率达到 0.70。方向 `forward`、`mirrored` 在 `trace_samples.py` 和诊断迁移定义。框锁状态、双角色启封、调整和确认由各自事实表推导。
