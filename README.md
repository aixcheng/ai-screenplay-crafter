# 🎬 AI 剧本制作家（AI Screenplay Crafter）
demo视频在bilibili搜阿片ovo,视频链接:【ai剧本制作家】https://www.bilibili.com/video/BV17CE86cEHP?vd_source=eec993144590d90d1778376ffdfe904b
> 小说→剧本 AI 辅助创作工具。6 Agent 协作，三阶段 Pipeline，分批预览编辑，用户项目管理。

[![Tests](https://img.shields.io/badge/tests-95%20passed-brightgreen)](tests/)
[![Python](https://img.shields.io/badge/python-3.11-blue)](https://python.org)
[![Vue](https://img.shields.io/badge/vue-3.x-42b883)](https://vuejs.org)
[![Neo4j](https://img.shields.io/badge/neo4j-5.x-008cc1)](https://neo4j.com)

## 📖 简介

将 3 章以上小说文本自动转化为：
- ✅ 符合行业规范的结构化 **YAML 剧本**（含空间调度标注）
- ✅ 可交互的 **人物关系知识图谱**（Neo4j 8节点10关系）
- ✅ **7 维度自动化质量评估报告**（连贯性/冲突密度/对白自然度/空间合理性/弧光完整性/对话饱满度/原文利用率）
- ✅ **分批预览编辑**：逐批生成，直接编辑对白动作，支持时间线排序和转场描述
- ✅ **用户系统**：注册登录、项目管理、创作历史

## 🏗️ 架构

```
用户注册/登录 → 新建项目 → 提交小说 → Phase 1 分析层 → Phase 2 分批生成 → Phase 3 校验层 → 导出剧本
                                        │                   │                │
                                   ┌────┼────┐         ┌────┼────┐      Agent ⑥
                                Agent① Agent② Agent③  Agent④ Agent⑤   7维评分+KG校验
                                人物提取 情节拆解 弧光追踪 剧本生成 空间调度
                                        │
                                 Neo4j 知识图谱 (8节点 10关系)
                                        │
                                 分批预览编辑（时间线/角色下拉/转场描述/↑↓排序）
```

### 创新点

| # | 创新点 | 说明 |
|---|--------|------|
| 🎭 | 性格弧光因果链 | 追踪角色性格转折 + 因果验证 |
| 🎬 | 空间调度引擎 | 站位/朝向/高低位/距离语义 |
| 🧠 | 内心→行动外化 | 小说内心独白 → 可拍摄外部行动 |
| 🕸️ | 8节点知识图谱 | Neo4j + 6条Cypher校验查询 |
| 🤖 | 6 Agent 协作 | 分析→生成→校验三阶段 |
| 📊 | 7维质量评分 | LLM-as-Judge 自动评估 |
| 📝 | 分批交互编辑 | 用户驱动逐批预览，统一时间线排序 |
| 🔍 | 密度校验 | 场景类型感知的结构评估，自动建议 |
| ⚡ | Token 优化 | 指令精简/智能截断/并行化，LLM开销降低40-55% |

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
# 95 passed
```

## 📁 项目结构

```
backend/
├── agents/          # 6 个 AI Agent
│   ├── character_extractor.py   # ① 人物提取
│   ├── scene_analyzer.py        # ② 情节拆解
│   ├── arc_tracker.py           # ③ 弧光追踪
│   ├── screenplay_generator.py  # ④ 剧本生成（分批）
│   ├── staging_engine.py        # ⑤ 空间调度
│   └── quality_reviewer.py      # ⑥ 终审校验（7维）
├── kg/              # 知识图谱 (Neo4j)
│   ├── models.py    # 8节点10关系
│   ├── builder.py   # 图构建
│   └── queries.py   # 6条Cypher校验
├── api/
│   ├── routes.py         # 核心 Pipeline 端点
│   ├── auth_routes.py    # 注册/登录/当前用户
│   └── project_routes.py # 项目 CRUD
├── models/
│   ├── task.py     # 任务状态机
│   ├── user.py     # 用户模型 (bcrypt)
│   └── project.py  # 项目模型
├── auth.py          # JWT 认证
├── orchestrator.py  # Pipeline 编排（用户驱动批次）
└── utils/
    ├── batch_builder.py   # 动态分批算法
    ├── batch_context.py   # 跨场景一致性上下文
    ├── rate_limit.py      # API 速率限制
    └── density_checker.py # 场景密度校验

frontend/src/
├── views/
│   ├── LandingView.vue     # 产品首页
│   ├── LoginView.vue       # 登录/注册
│   ├── ProjectsView.vue    # 我的剧本
│   ├── NewProjectView.vue  # 新建项目
│   └── AnalyzeView.vue     # 分批预览编辑
├── stores/
│   ├── auth.js    # 认证状态 (JWT)
│   └── task.js    # 任务状态
└── router/
```

## 🔌 API

### 认证
| 端点 | 方法 | 功能 |
|------|------|------|
| `/api/auth/register` | POST | 注册 |
| `/api/auth/login` | POST | 登录（返回JWT） |
| `/api/auth/me` | GET | 当前用户信息 |

### 项目
| 端点 | 方法 | 功能 |
|------|------|------|
| `/api/projects` | GET | 项目列表 |
| `/api/projects` | POST | 创建项目 |
| `/api/projects/<id>` | GET | 项目详情 |
| `/api/projects/<id>` | PUT | 更新项目 |
| `/api/projects/<id>` | DELETE | 删除项目 |

### 剧本创作
| 端点 | 方法 | 功能 |
|------|------|------|
| `/api/ping` | GET | 健康检查 |
| `/api/analyze` | POST | 提交小说，启动 Pipeline |
| `/api/status/<id>` | GET | 查询进度（含分批状态） |
| `/api/status/<id>/stream` | GET | SSE 实时推送任务状态 |
| `/api/batch/<id>/<n>` | GET | 获取第 N 批场景 |
| `/api/batch/<id>/<n>` | PUT | 保存编辑 + 推进下一批 |
| `/api/batch/<id>/<n>/regenerate` | POST | 重新生成当前批 |
| `/api/screenplay/<id>` | GET | 获取完整剧本 |
| `/api/report/<id>` | GET | 获取评估报告 |
| `/api/export/<id>` | GET | 下载剧本 YAML |

## 🛠️ 技术栈

| 层 | 技术 |
|----|------|
| 前端 | Vue 3 + Element Plus + Vite + Pinia + Axios |
| 后端 | Python Flask + DeepSeek API + JWT + bcrypt |
| 图数据库 | Neo4j 5.x |
| 元数据 | SQLite（用户/项目/任务） |
| 部署 | Docker Compose |
