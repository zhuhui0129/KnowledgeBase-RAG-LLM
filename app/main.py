# -*- coding: utf-8 -*-
"""
CRM 系统主入口
"""
import sys
import os
from pathlib import Path

# 将项目根目录添加到 Python 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import streamlit as st
from core.config import APP_NAME, APP_VERSION

# 页面配置
st.set_page_config(
    page_title=APP_NAME,
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 页面标题
st.title(f"📊 {APP_NAME}")
st.caption(f"版本 {APP_VERSION}")

# 侧边栏
with st.sidebar:
    st.header("导航菜单")

    # 菜单项
    menu_items = {
        "📈 仪表盘": "dashboard",
        "👥 客户管理": "customers",
        "🎯 销售线索": "leads",
        "💼 商机管理": "opportunities",
        "📋 任务管理": "tasks",
        "📢 营销活动": "marketing",
        "📊 数据报表": "reports",
        "⚙️ 系统设置": "settings"
    }

    # 页面选择
    selected_page = st.radio(
        "选择页面",
        options=list(menu_items.keys()),
        label_visibility="collapsed"
    )

    st.divider()

    # 快速统计
    st.subheader("快速统计")

    # 导入模型获取统计
    from models.customer import Customer
    from models.lead import Lead
    from models.task import Task

    customer_count = Customer.count()
    lead_count = Lead.count()
    task_count = Task.get_pending_count()

    st.metric("客户总数", customer_count)
    st.metric("线索总数", lead_count)
    st.metric("待办任务", task_count)

    st.divider()

    # 版权信息
    st.caption("© 2024 CRM 系统")

# 根据选择显示对应页面
page_key = menu_items[selected_page]

if page_key == "dashboard":
    from app.pages.dashboard import render
elif page_key == "customers":
    from app.pages.customers import render
elif page_key == "leads":
    from app.pages.leads import render
elif page_key == "opportunities":
    from app.pages.opportunities import render
elif page_key == "tasks":
    from app.pages.tasks import render
elif page_key == "marketing":
    from app.pages.marketing import render
elif page_key == "reports":
    from app.pages.reports import render
elif page_key == "settings":
    from app.pages.settings import render

# 渲染页面
try:
    render()
except Exception as e:
    st.error(f"页面加载失败: {str(e)}")
    st.info("该功能正在开发中...")
