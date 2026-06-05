# 🎬 AI 剧本制作家（AI Screenplay Crafter）

> 小说→剧本 AI 辅助创作工具。6 Agent 协作，三阶段 Pipeline，8 节点知识图谱。

[![Tests](https://img.shields.io/badge/tests-58%20passed-brightgreen)](tests/)
[![Python](https://img.shields.io/badge/python-3.11-blue)](https://python.org)
[![Vue](https://img.shields.io/badge/vue-3.x-42b883)](https://vuejs.org)
[![Neo4j](https://img.shields.io/badge/neo4j-5.x-008cc1)](https://neo4j.com)

## 📖 简介

将 3 章以上小说文本自动转化为：
- ✅ 符合行业规范的结构化 **YAML 剧本**（含空间调度标注）
- ✅ 可交互的 **人物关系知识图谱**（Neo4j 8节点10关系）
- ✅ **5 维度自动化质量评估报告**（连贯性/冲突密度/对白自然度/空间合理性/弧光完整性）

## 🏗️ 架构

```
用户上传小说 → Phase 1 分析层 → Phase 2 生成层 → Phase 3 校验层 → 成品剧本
                   │                   │                │
              ┌────┼────┐         ┌────┼────┐      Agent ⑥
           Agent① Agent② Agent③  Agent④ Agent⑤   5维评分+KG校验
           人物提取 情节拆解 弧光追踪 剧本生成 空间调度
                   │
            Neo4j 知识图谱 (8节点 10关系)
```

### 6 大创新点

| # | 创新点 | 说明 |
|---|--------|------|
| 🎭 | 性格弧光因果链 | 追踪角色性格转折 + 因果验证 |
| 🎬 | 空间调度引擎 | 站位/朝向/高低位/距离语义 |
| 🧠 | 内心→行动外化 | 小说内心独白 → 可拍摄外部行动 |
| 🕸️ | 8节点知识图谱 | Neo4j + 4条Cypher校验查询 |
| 🤖 | 6 Agent 协作 | 分析→生成→校验三阶段 |
| 📊 | 5维质量评分 | LLM-as-Judge 自动评估 |

## 🚀 快速启动

```bash
# 1. 配置
cp .env.example .env
# 编辑 .env，填入 DEEPSEEK_API_KEY

# 2. 后端
pip install -r requirements.txt
python -m backend.app
# → http://localhost:5000

# 3. 前端
cd frontend && npm install && npx vite
# → http://localhost:3000

# 4. Docker 一键部署
docker-compose up -d
```

## 🧪 测试

```bash
python -m pytest tests/ -v
# 58 passed
```

## 📁 项目结构

```
backend/
├── agents/          # 6 个 AI Agent
│   ├── character_extractor.py   # ① 人物提取
│   ├── scene_analyzer.py        # ② 情节拆解
│   ├── arc_tracker.py           # ③ 弧光追踪
│   ├── screenplay_generator.py  # ④ 剧本生成
│   ├── staging_engine.py        # ⑤ 空间调度
│   └── quality_reviewer.py      # ⑥ 终审校验
├── kg/              # 知识图谱 (Neo4j)
│   ├── models.py    # 8节点10关系
│   ├── builder.py   # 图构建
│   └── queries.py   # 4条Cypher校验
├── orchestrator.py  # Pipeline 编排
├── api/routes.py    # 7 REST 端点
├── models/task.py   # SQLite 状态机
└── schema/          # YAML Schema v2.0

frontend/src/
├── views/           # 6 页面（上传→进度→确认→剧本→报告→导出）
├── components/      # 可复用组件
├── router/          # Vue Router
└── stores/          # Pinia 状态管理
```

## 🔌 API

| 端点 | 方法 | 功能 |
|------|------|------|
| `/api/ping` | GET | 健康检查 |
| `/api/analyze` | POST | 提交小说，启动 Pipeline |
| `/api/status/<id>` | GET | 查询进度 |
| `/api/screenplay/<id>` | GET | 获取剧本 YAML |
| `/api/review/<id>` | PUT | 保存用户修改 |
| `/api/report/<id>` | GET | 获取评估报告 |
| `/api/kg/<id>` | GET | 获取知识图谱 |
| `/api/export/<id>` | GET | 导出文件 |

## 🛠️ 技术栈

| 层 | 技术 |
|----|------|
| 前端 | Vue 3 + Element Plus + D3.js + Vite |
| 后端 | Python Flask + DeepSeek API |
| 图数据库 | Neo4j 5.x |
| 元数据 | SQLite |
| 部署 | Docker Compose |
