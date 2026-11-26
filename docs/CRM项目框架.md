# CRM 客户关系管理系统 - 项目框架

## 📁 项目结构

```
crm_system/
├── app/                          # Streamlit Web 应用
│   ├── __init__.py
│   ├── main.py                   # 主入口
│   ├── pages/                    # 页面模块
│   │   ├── __init__.py
│   │   ├── dashboard.py         # 仪表盘
│   │   ├── customers.py         # 客户管理
│   │   ├── leads.py             # 销售线索
│   │   ├── marketing.py         # 营销自动化
│   │   ├── reports.py           # 数据报表
│   │   └── settings.py          # 系统设置
│   └── components/               # 公共组件
│       ├── __init__.py
│       ├── sidebar.py           # 侧边栏
│       ├── table.py             # 表格组件
│       └── form.py              # 表单组件
│
├── core/                         # 核心业务逻辑
│   ├── __init__.py
│   ├── config.py                 # 配置管理
│   ├── database.py               # 数据库连接
│   └── constants.py              # 常量定义
│
├── models/                       # 数据模型
│   ├── __init__.py
│   ├── customer.py               # 客户模型
│   ├── lead.py                   # 线索模型
│   ├── opportunity.py           # 商机模型
│   ├── task.py                   # 任务模型
│   └── campaign.py               # 营销活动模型
│
├── services/                     # 业务服务层
│   ├── __init__.py
│   ├── customer_service.py       # 客户服务
│   ├── lead_service.py           # 线索服务
│   ├── opportunity_service.py   # 商机服务
│   ├── task_service.py           # 任务服务
│   ├── campaign_service.py       # 营销服务
│   └── report_service.py         # 报表服务
│
├── utils/                        # 工具函数
│   ├── __init__.py
│   ├── helpers.py                # 通用工具
│   ├── validators.py             # 数据验证
│   └── formatters.py             # 格式化工具
│
├── data/                         # 数据存储（可选 SQLite）
│   └── crm.db                   # SQLite 数据库
│
├── requirements.txt              # 依赖清单
├── .env                          # 环境变量
├── .gitignore                    # Git 忽略配置
├── CLAUDE.md                     # 项目说明文档
└── README.md                     # 项目说明
```

## 🗑️ 需要删除的文件

以下是当前项目中**不再需要**的文件/目录，可以删除：

### 1. 原 RAG 相关文件（全部删除）
```
app_chat.py          # 酒店问答聊天页面
app_upload.py        # 文件上传页面
rag.py               # RAG 核心逻辑
hotel_agent.py       # 酒店智能体
hotel_tools.py       # 酒店工具
weather_tool.py      # 天气工具
```

### 2. 原知识库相关文件（全部删除）
```
knowledge_base.py    # 知识库服务
vector_stores.py     # 向量存储
file_history_store.py # 文件历史存储
config_data.py       # 配置（需重建）
```

### 3. 原资产文件（可删除或保留）
```
assets/              # 酒店相关资产（可删除）
├── 尺码推荐.txt
├── 洗涤养护.txt
├── 颜色推荐.txt
├── 酒店介绍.txt
├── 房型价格.txt
├── 酒店服务设施.txt
├── 预订退订政策.txt
├── 酒店常见问题.txt
├── chat_demo1.png
└── chat_demo2.png
```

### 4. 原数据库（需删除）
```
chroma_db/           # Chroma 向量数据库
md5.text             # MD5 去重记录
```

### 5. IDE 配置（可选删除）
```
.idea/               # PyCharm 配置
__pycache__/         # Python 缓存
```

## ✅ 建议保留的文件

```
requirements.txt     # 依赖清单（需补充 CRM 相关包）
.gitignore          # Git 忽略配置
README.md           # 项目说明（需重写）
LICENSE             # 许可证
```

## 📝 新增依赖（requirements.txt）

需要添加以下依赖：
```
streamlit>=1.35.0
streamlit-authenticator  # 登录认证
sqlalchemy             # ORM
sqlite3                # 内置数据库
pandas                 # 数据处理
plotly                 # 图表
python-multipart       # 文件上传
python-dotenv          # 环境变量
```

---

**请告诉我：**
1. 上述框架是否符合你的需求？
2. 哪些目录/文件你希望保留？
3. 是否有特别的功能优先级？

确认后，我来帮你删除不需要的文件，然后创建新的项目框架！
