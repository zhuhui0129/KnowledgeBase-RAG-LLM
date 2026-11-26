# CRM 客户关系管理系统

## 项目简介

这是一套基于 Streamlit 的 CRM 客户关系管理系统，帮助企业管理客户信息、销售线索、营销活动和数据分析。

## 功能模块

### 1. 仪表盘 (Dashboard)
- 关键指标展示（客户数量、线索转化、销售额等）
- 数据可视化图表
- 快速操作入口

### 2. 客户管理 (Customers)
- 客户信息 CRUD（创建、读取、更新、删除）
- 客户分类（个人、企业、VIP）
- 客户跟进记录
- 客户数据分析

### 3. 销售线索 (Leads)
- 线索来源管理
- 线索分配与跟进
- 线索转化漏斗
- 自动评分机制

### 4. 营销自动化 (Marketing)
- 营销活动管理
- 邮件营销模板
- 活动效果分析
- 自动化工作流

### 5. 数据报表 (Reports)
- 销售报表
- 客户分析报表
- 营销效果报表
- 自定义报表生成

### 6. 系统设置 (Settings)
- 用户管理
- 权限配置
- 系统参数
- 数据导入导出

## 技术栈

- **前端**: Streamlit
- **后端**: Python
- **数据库**: SQLite（可选 MySQL/PostgreSQL）
- **数据处理**: Pandas
- **图表**: Plotly

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境

复制 `.env.example` 为 `.env` 并配置：

```env
DATABASE_URL=sqlite:///data/crm.db
SECRET_KEY=your-secret-key
```

### 3. 启动应用

```bash
streamlit run app/main.py
```

### 4. 访问系统

打开浏览器访问 http://localhost:8501

## 项目结构

```
crm_system/
├── app/                    # Streamlit 应用
│   ├── main.py             # 主入口
│   ├── pages/              # 页面模块
│   └── components/         # 公共组件
├── core/                   # 核心逻辑
├── models/                 # 数据模型
├── services/               # 业务服务
├── utils/                  # 工具函数
├── data/                   # 数据存储
└── docs/                   # 文档
```

## 数据模型

### 客户 (Customer)
- 基本信息（姓名、电话、邮箱等）
- 类型（个人/企业）
- 等级（普通/重要/VIP）
- 创建时间、更新时间

### 线索 (Lead)
- 来源渠道
- 状态（新建/跟进中/已转化/已放弃）
- 负责人员
- 转化时间

### 商机 (Opportunity)
- 关联客户
- 商机金额
- 阶段（需求确认/方案报价/谈判/成交）
- 预计成交时间

### 任务 (Task)
- 关联客户/线索
- 任务类型
- 截止时间
- 状态（待处理/进行中/已完成）

### 营销活动 (Campaign)
- 活动类型
- 开始/结束时间
- 目标受众
- 效果指标

## 许可证

MIT License
