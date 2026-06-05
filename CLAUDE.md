# AI 剧本制作家（AI Screenplay Crafter）

> 小说→剧本 AI 辅助创作工具。6 Agent 协作，三阶段 Pipeline，8 节点知识图谱。

## 项目简介

将 3 章以上小说文本自动转化为：
- 符合行业规范的结构化 YAML 剧本（含空间调度标注）
- 可交互的人物关系知识图谱（Neo4j）
- 5 维度自动化质量评估报告

## 技术栈

| 层 | 技术 |
|----|------|
| 前端 | Vue 3 + Element Plus + D3.js + Vite |
| 后端 | Python Flask + DeepSeek API (OpenAI SDK) |
| 图数据库 | Neo4j 5.x (Cypher) |
| 元数据库 | SQLite |
| 部署 | Docker Compose |

## 快速启动

```bash
# 1. 配置环境变量
cp .env.example .env
# 编辑 .env，填入 DEEPSEEK_API_KEY

# 2. 安装后端依赖
pip install -r requirements.txt

# 3. 启动后端
python -m backend.app
# → http://localhost:5000

# 4. 启动前端（新终端）
cd frontend && npm install && npx vite
# → http://localhost:3000

# Docker 一键部署
docker-compose up -d
```

## 运行测试

```bash
python -m pytest tests/ -v
```

## 项目结构

```
backend/
├── app.py              # Flask 应用工厂
├── config.py           # 环境变量统一管理
├── orchestrator.py     # 三阶段 Pipeline 编排器
├── agents/             # 6 个 AI Agent
│   ├── base.py         # Agent 基类（LLM 调用+指数退避 retry）
│   ├── character_extractor.py  # ① 人物提取
│   ├── scene_analyzer.py       # ② 情节拆解
│   ├── arc_tracker.py          # ③ 弧光追踪
│   ├── screenplay_generator.py # ④ 剧本生成
│   ├── staging_engine.py       # ⑤ 空间调度
│   └── quality_reviewer.py     # ⑥ 终审校验
├── kg/                 # 知识图谱
│   ├── models.py       # 8 节点 + 10 关系数据类
│   ├── builder.py      # Neo4j 图构建器
│   └── queries.py      # 4 条 Cypher 校验查询
├── api/routes.py       # 7 个 REST 端点
├── models/task.py      # SQLite 任务状态机
├── schema/
│   └── screenplay_schema.py  # YAML Schema v2.0 Python 类型
└── utils/
    ├── ac_automaton.py # AC 自动机实体匹配
    └── text_splitter.py # 章节切分

frontend/src/
├── views/              # 6 页面
├── components/         # 10 组件
├── router/index.js     # 路由
└── stores/task.js      # Pinia 状态管理

tests/                  # pytest 按模块分层
```

## 设计文档

- 设计文档: `docs/superpowers/specs/2026-06-05-AI小说转剧本工具-设计文档.md`
- 实现计划: `docs/superpowers/plans/2026-06-05-实现计划.md`

## API 速查

| 端点 | 方法 | 功能 |
|------|------|------|
| `/api/ping` | GET | 健康检查 |
| `/api/analyze` | POST | 提交小说，启动 Pipeline |
| `/api/status/<id>` | GET | 查询 Pipeline 进度 |
| `/api/screenplay/<id>` | GET | 获取剧本 YAML |
| `/api/review/<id>` | PUT | 提交元数据修正 |
| `/api/report/<id>` | GET | 获取评估报告 |
| `/api/kg/<id>` | GET | 获取知识图谱数据 |
| `/api/export/<id>` | GET | 导出文件 |
