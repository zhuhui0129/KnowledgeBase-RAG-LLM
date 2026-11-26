# -*- coding: utf-8 -*-
"""
仪表盘页面
"""
import streamlit as st
from datetime import datetime
from models.customer import Customer
from models.lead import Lead
from models.opportunity import Opportunity
from models.task import Task
from core.config import LEAD_STATUS, OPPORTUNITY_STAGES


def render():
    """渲染仪表盘"""

    st.header("📈 数据概览")
    st.divider()

    # 核心指标
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        customer_count = Customer.count()
        st.metric("客户总数", customer_count, delta=None)

    with col2:
        lead_count = Lead.count()
        st.metric("线索总数", lead_count, delta=None)

    with col3:
        opportunity_total = Opportunity.get_total_amount()
        st.metric("商机总金额", f"¥{opportunity_total:,.0f}", delta=None)

    with col4:
        pending_tasks = Task.get_pending_count()
        overdue_tasks = Task.get_overdue_count()
        st.metric("待办任务", pending_tasks, delta=f"-{overdue_tasks} 逾期" if overdue_tasks else None)

    st.divider()

    # 图表区域
    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("🎯 线索状态分布")

        # 获取线索状态统计
        status_data = Lead.get_by_status()

        # 准备数据
        labels = [LEAD_STATUS.get(s, s) for s in status_data.keys()]
        values = list(status_data.values())

        if values:
            # 使用柱状图
            import pandas as pd
            df = pd.DataFrame({
                "状态": labels,
                "数量": values
            })
            st.bar_chart(df.set_index("状态"))
        else:
            st.info("暂无线索数据")

    with col_right:
        st.subheader("💼 商机阶段分布")

        # 获取商机阶段统计
        stage_data = Opportunity.get_by_stage()

        # 准备数据
        labels = [OPPORTUNITY_STAGES.get(s, s) for s in stage_data.keys()]
        values = [stage_data[s]["count"] for s in stage_data.keys()]

        if values:
            import pandas as pd
            df = pd.DataFrame({
                "阶段": labels,
                "数量": values
            })
            st.bar_chart(df.set_index("阶段"))
        else:
            st.info("暂无商机数据")

    st.divider()

    # 近期任务
    st.subheader("📋 待处理任务")

    tasks = Task.get_all(page=1, page_size=5, status="pending")

    if tasks:
        for task in tasks:
            with st.container():
                col1, col2, col3 = st.columns([3, 2, 1])
                with col1:
                    st.write(f"**{task.title}**")
                with col2:
                    st.caption(f"优先级: {task.priority}")
                with col3:
                    if task.due_date:
                        st.caption(f"截止: {task.due_date}")
                st.divider()
    else:
        st.success("暂无待处理任务！")

    st.divider()

    # 快速操作
    st.subheader("⚡ 快速操作")

    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button("➕ 添加客户", use_container_width=True):
            st.switch_page("app/pages/customers.py")

    with col2:
        if st.button("🎯 添加线索", use_container_width=True):
            st.switch_page("app/pages/leads.py")

    with col3:
        if st.button("📋 创建任务", use_container_width=True):
            st.switch_page("app/pages/tasks.py")

    st.divider()

    # 最近活动
    st.subheader("📝 最近动态")

    st.info("功能开发中...")
