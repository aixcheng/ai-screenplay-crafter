# AI 剧本制作家（AI Screenplay Crafter）

> 小说→剧本 AI 辅助创作工具。6 Agent 协作，三阶段 Pipeline，8 节点知识图谱。

## 项目简介

将 3 章以上小说文本自动转化为：
- 符合行业规范的结构化 YAML 剧本（含空间调度标注）
- 可交互的人物关系知识图谱（Neo4j）
- 5 维度自动化质量评估报告

## ⚠️ PR 提交规范（比赛要求，必须严格遵守）

**1. 基于 PR 添加新功能。** 所有代码变更必须通过 Pull Request 提交，禁止直接推送到 master。

**2. 每个 PR 只做一件事。** 一个 PR = 一个独立功能。粒度尽可能小，大功能必须拆分为多个独立 PR 分步提交。

**3. PR 标题与描述格式（缺一不可）：**

```
标题: feat: <一句话说明本PR新增/修改了什么>

## 功能描述
<说明该功能的作用与使用方式>

## 实现思路
<简要说明技术选型或核心实现逻辑>

## 测试方式
<如何验证该功能正常运行，附测试命令和预期结果>

## 测试结果
<粘贴实际测试输出>
```

**4. 合并后 master 必须可运行。** 每次 PR 合并前，必须在分支上执行全量测试，确认全部通过后才能合并。评委在任意时间查看 master 应能复现演示效果。

**5. 工作流程：**
```bash
# 1. 从 master 创建功能分支
git checkout master && git pull
git checkout -b feat/<功能名>

# 2. 开发 + 测试
python -m pytest tests/ -v  # 必须全部通过

# 3. 提交并推送分支
git add <files>
git commit -m "feat: <简短描述>"
git push origin feat/<功能名>

# 4. 通过 gh CLI 创建 PR（标题+描述严格按模板）
gh pr create --title "feat: <一句话描述>" --body "<完整PR描述>"

# 5. 审查通过后合并到 master
gh pr merge <PR号> --merge

# 6. 验证 master 可运行
git checkout master && git pull
python -m pytest tests/ -v  # 确认全部通过
```

---

## 技术栈

| 层 | 技术 |
|----|------|
| 前端 | Vue 3 + Element Plus + D3.js + Vite |
| 后端 | Python Flask + DeepSeek API (OpenAI SDK) |
| 图数据库 | Neo4j 5.x (Cypher) |
| 元数据库 | SQLite |
| 部署 | Docker Compose |

## 当前状态

- **全 Pipeline 跑通**：58 tests，20 PRs
- **Neo4j 已激活**：Neo4j Desktop 运行中，密码 `screenplay2026`
- **质量重构中**：Agent ④ 需改成逐批生成（5场景/批），拿到原文+戏剧节拍
- **重构设计**：`docs/superpowers/specs/2026-06-06-质量重构设计-进行中.md`
- **环境变量**：`DEEPSEEK_API_KEY` 在系统环境变量，Neo4j 密码在 `config.py` 硬编码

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
