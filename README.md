# HelloAgents智能旅行助手 🌍✈️

基于HelloAgents框架构建的智能旅行规划助手,集成高德地图MCP服务,提供个性化的旅行计划生成。

## ✨ 功能特点

- 🤖 **AI驱动的旅行规划**: 基于HelloAgents框架的SimpleAgent,智能生成详细的多日旅程
- 🗺️ **高德地图集成**: 通过MCP协议接入高德地图服务,支持景点搜索、路线规划、天气查询
- 🧠 **智能工具调用**: Agent自动调用高德地图MCP工具,获取实时POI、路线和天气信息
- 🎨 **现代化前端**: Vue3 + TypeScript + Vite,响应式设计,流畅的用户体验
- 📱 **完整功能**: 包含住宿、交通、餐饮和景点游览时间推荐

## 🏗️ 技术栈

### 后端
- **多智能体编排**: LangGraph (并行搜索 + 汇总规划)
- **Agent框架**: HelloAgents (SimpleAgent, MCP协议)
- **API**: FastAPI + SSE 流式输出
- **MCP工具**: amap-mcp-server (高德地图)
- **LLM**: 支持多种LLM提供商(OpenAI, DeepSeek等)
- **数据校验**: Pydantic v2 结构化输出

### 前端
- **框架**: Vue 3 + TypeScript
- **构建工具**: Vite
- **UI组件库**: Ant Design Vue
- **地图服务**: 高德地图 JavaScript API
- **HTTP客户端**: Axios

## 📁 项目结构

```
helloagents-trip-planner/
├── backend/                    # 后端服务
│   ├── app/
│   │   ├── agents/            # HelloAgents SimpleAgent (原始方案)
│   │   │   └── trip_planner_agent.py
│   │   ├── graph/             # LangGraph 多智能体编排 (新方案)
│   │   │   ├── state.py       #   全局状态定义 (TypedDict)
│   │   │   ├── tools.py       #   LangChain @tool 封装
│   │   │   ├── nodes.py       #   节点函数 (attraction/weather/hotel/planner/error)
│   │   │   └── builder.py     #   StateGraph 构建与编译
│   │   ├── api/               # FastAPI路由
│   │   │   ├── main.py
│   │   │   └── routes/
│   │   │       ├── trip.py
│   │   │       ├── poi.py
│   │   │       └── map.py
│   │   ├── services/          # 服务层
│   │   │   ├── amap_service.py  #   高德地图MCP封装 (含结构化解析)
│   │   │   ├── llm_service.py   #   LLM单例 (HelloAgents + LangChain)
│   │   │   └── unsplash_service.py  # Unsplash图片服务
│   │   ├── models/            # 数据模型
│   │   │   └── schemas.py
│   │   └── config.py          # 配置管理
│   ├── test_amap_service.py   # 高德地图服务测试脚本
│   ├── requirements.txt
│   ├── .env.example
│   └── .gitignore
├── frontend/                   # 前端应用
│   ├── src/
│   │   ├── components/        # Vue组件
│   │   ├── services/          # API服务
│   │   ├── types/             # TypeScript类型
│   │   └── views/             # 页面视图
│   ├── package.json
│   └── vite.config.ts
└── README.md
```

## 🚀 快速开始

### 前提条件

- Python 3.10+
- Node.js 16+
- 高德地图API密钥 (Web服务API和Web端(JS API))
- LLM API密钥 (OpenAI/DeepSeek等)

### 后端安装

1. 进入后端目录
```bash
cd backend
```

2. 创建虚拟环境
```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
```

3. 安装依赖
```bash
pip install -r requirements.txt
```

4. 配置环境变量
```bash
cp .env.example .env
# 编辑.env文件,填入你的API密钥
```

5. 启动后端服务
```bash
uvicorn app.api.main:app --reload --host 0.0.0.0 --port 8000
```

### 前端安装

1. 进入前端目录
```bash
cd frontend
```

2. 安装依赖
```bash
npm install
```

3. 配置环境变量
```bash
# 创建.env文件, 填入高德地图Web API Key 和 Web端JS API Key
cp .env.example .env
```

4. 启动开发服务器
```bash
npm run dev
```

5. 打开浏览器访问 `http://localhost:5173`

## 📝 使用指南

1. 在首页填写旅行信息:
   - 目的地城市
   - 旅行日期和天数
   - 交通方式偏好
   - 住宿偏好
   - 旅行风格标签

2. 点击"生成旅行计划"按钮

3. 系统将:
   - 调用HelloAgents Agent生成初步计划
   - Agent自动调用高德地图MCP工具搜索景点
   - Agent获取天气信息和路线规划
   - 整合所有信息生成完整行程

4. 查看结果:
   - 每日详细行程
   - 景点信息与地图标记
   - 交通路线规划
   - 天气预报
   - 餐饮推荐

## 🔧 核心实现

### LangGraph 多智能体编排 (新方案)

采用并行搜索 + 汇总规划的两阶段架构，显著提升响应速度：

```
START → (景点搜索 ‖ 天气查询 ‖ 酒店搜索) → 行程汇总 → END
          (三路并行 fan-out)                  (structured output)
                                                  ↓ (error)
                                            兜底计划 → END
```

```python
from app.graph.builder import get_trip_graph

# 构建初始状态
initial_state = {
    "city": "北京", "travel_days": 3, ...
}

# 执行图 (三路并行搜索 → 汇总规划)
graph = get_trip_graph()
result = await graph.ainvoke(initial_state)
```

### 高德地图服务封装 (增强版)

MCP工具返回的原始字符串 → 三级降级JSON解析 → 结构化Pydantic模型：

```python
from app.services.amap_service import get_amap_service

service = get_amap_service()

# POI搜索 → List[POIInfo] (自动解析坐标、地址)
pois = service.search_poi("故宫", "北京")

# 天气查询 → List[WeatherInfo] (字段映射: dayweather→day_weather)
weather = service.get_weather("北京")

# 路线规划 → {distance, duration, route_type, raw}
route = service.plan_route("北京西站", "故宫", route_type="driving")

# 地理编码 → Location(longitude, latitude)
loc = service.geocode("北京故宫")
```

### 多轮对话与记忆 (MemorySaver)

基于 LangGraph `MemorySaver` 实现短期对话记忆，支持多线程隔离和增量修改：

```python
# 1. 生成行程（自动创建 thread_id）
plan_response = POST /api/trip/plan {...}
# → {"thread_id": "xxx-xxx", "data": TripPlan}

# 2. 修改行程（相同 thread_id，保留上下文）
modify_response = POST /api/trip/modify {
    "thread_id": "xxx-xxx",
    "modify_request": "把第一天的酒店换成五星级"
}
# → 只修改酒店，其余内容保持不变

# 3. 继续修改（最多5轮）
modify_response = POST /api/trip/modify {
    "thread_id": "xxx-xxx",
    "modify_request": "第二天增加长城景点"
}
```

**架构特点:**
- `MemorySaver` 按 `thread_id` 隔离 checkpoint，多用户互不干扰
- `action` 字段控制图路由：`"plan"` → 三路并行搜索，`"modify"` → 直接修改节点
- `conversation_round` 跟踪对话轮数，最多支持 5 轮增量修改
- 修改时 LLM 接收完整原计划 JSON，指令"只修改指定内容，其余不变"
- 结构化输出失败时自动降级为 JSON 解析（兼容 DeepSeek 等模型）

### HelloAgents Agent (原始方案)

```python
from hello_agents import SimpleAgent, HelloAgentsLLM
from hello_agents.tools import MCPTool

# 创建高德地图MCP工具
amap_tool = MCPTool(
    name="amap",
    server_command=["uvx", "amap-mcp-server"],
    env={"AMAP_MAPS_API_KEY": "your_api_key"},
    auto_expand=True
)

# 创建旅行规划Agent
agent = SimpleAgent(
    name="旅行规划助手",
    llm=HelloAgentsLLM(),
    system_prompt="你是一个专业的旅行规划助手..."
)

# 添加工具
agent.add_tool(amap_tool)
```

### MCP工具调用

Agent可以自动调用以下高德地图MCP工具:
- `maps_text_search`: 搜索景点POI
- `maps_weather`: 查询天气
- `maps_direction_walking_by_address`: 步行路线规划
- `maps_direction_driving_by_address`: 驾车路线规划
- `maps_direction_transit_integrated_by_address`: 公共交通路线规划

## 📄 API文档

启动后端服务后,访问 `http://localhost:8000/docs` 查看完整的API文档。

主要端点:
- `POST /api/trip/plan` - 生成旅行计划 (LangGraph 并行架构 + MemorySaver)
- `POST /api/trip/modify` - 修改已有行程 (多轮对话, 增量修改, 最多5轮)
- `POST /api/trip/plan/stream` - 流式生成 (SSE, 实时进度)
- `GET /api/trip/health` - 服务健康检查
- `GET /api/poi/search` - 搜索POI
- `GET /api/map/weather` - 查询天气
- `POST /api/map/route` - 规划路线

## 🧪 测试

### 高德地图服务测试

```bash
cd backend
python test_amap_service.py
```

测试分两阶段：
- **阶段1 (无需API Key)**: 验证JSON解析器、坐标解析器、异常处理等纯函数逻辑
- **阶段2 (需API Key)**: 测试 POI搜索 / 天气查询 / 路线规划 / 地理编码 真实调用

在 PyCharm 中可直接右键 `test_amap_service.py` → Run 一键运行。

### 多轮对话记忆测试

```bash
cd backend
python test_memory.py
```

测试内容：
- 行程生成 → 获取 thread_id
- 第1轮修改（换酒店）→ 验证只改指定内容
- 第2轮修改（加景点）→ 验证上下文保持
- 第3轮修改（改交通）→ 验证轮数递增
- 线程隔离验证 → 不同城市、不同 thread_id 互不干扰

## 🤝 贡献指南

欢迎提交Pull Request或Issue!

## 📜 开源协议

CC BY-NC-SA 4.0

## 🙏 致谢

- [HelloAgents](https://github.com/datawhalechina/Hello-Agents) - 智能体教程
- [HelloAgents框架](https://github.com/jjyaoao/HelloAgents) - 智能体框架
- [高德地图开放平台](https://lbs.amap.com/) - 地图服务
- [amap-mcp-server](https://github.com/sugarforever/amap-mcp-server) - 高德地图MCP服务器

---

**HelloAgents智能旅行助手** - 让旅行计划变得简单而智能 🌈

