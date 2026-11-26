# -*- coding: utf-8 -*-
"""
任务管理页面
"""
import streamlit as st
from models.task import Task
from core.config import TASK_PRIORITIES, TASK_STATUS


def render():
    """渲染任务管理页面"""

    st.header("📋 任务管理")
    st.divider()

    # 筛选
    col1, col2 = st.columns([3, 1])

    with col1:
        keyword = st.text_input("🔍 搜索任务", placeholder="输入任务标题")

    with col2:
        status_filter = st.selectbox("任务状态", ["全部"] + list(TASK_STATUS.values()),
                                    format_func=lambda x: x)

    # 获取任务列表
    page = st.session_state.get("task_page", 1)
    page_size = 20

    # 转换筛选条件
    status_value = ""
    if status_filter != "全部":
        for k, v in TASK_STATUS.items():
            if v == status_filter:
                status_value = k
                break

    tasks = Task.get_all(page=page, page_size=page_size, status=status_value)

    # 统计
    pending_count = Task.get_pending_count()
    overdue_count = Task.get_overdue_count()

    # 显示统计
    col_stat1, col_stat2, col_stat3 = st.columns(3)
    with col_stat1:
        st.metric("待处理任务", pending_count)
    with col_stat2:
        st.metric("逾期任务", overdue_count)
    with col_stat3:
        st.metric("任务总数", Task.count())

    st.divider()

    # 显示任务列表
    st.subheader("任务列表")

    if tasks:
        for task in tasks:
            priority_emoji = {"low": "🟢", "medium": "🟡", "high": "🟠", "urgent": "🔴"}.get(task.priority, "⚪")

            with st.expander(f"{priority_emoji} {task.title} - {TASK_STATUS.get(task.status, task.status)}"):
                col1, col2, col3 = st.columns(3)

                with col1:
                    st.write(f"**任务标题**: {task.title}")
                    st.write(f"**类型**: {task.task_type or '未设置'}")
                    st.write(f"**优先级**: {TASK_PRIORITIES.get(task.priority, task.priority)}")

                with col2:
                    st.write(f"**状态**: {TASK_STATUS.get(task.status, task.status)}")
                    st.write(f"**负责人**: {task.assigned_to or '未分配'}")
                    if task.due_date:
                        st.write(f"**截止日期**: {task.due_date}")

                with col3:
                    st.write(f"**描述**: {task.description or '无'}")

                # 操作按钮
                col_btn1, col_btn2, col_btn3 = st.columns(3)

                with col_btn1:
                    if task.status != "completed":
                        if st.button(f"✅ 完成", key=f"complete_{task.id}"):
                            task.complete()
                            st.success("任务已完成！")
                            st.rerun()

                with col_btn2:
                    if st.button(f"✏️ 编辑", key=f"edit_task_{task.id}"):
                        st.session_state["edit_task_id"] = task.id

                with col_btn3:
                    if st.button(f"🗑️ 删除", key=f"delete_task_{task.id}"):
                        task.delete()
                        st.success(f"已删除任务: {task.title}")
                        st.rerun()

    else:
        st.info("暂无任务数据，请添加任务")

    st.divider()

    # 添加任务表单
    st.subheader("➕ 添加新任务")

    with st.form("add_task_form"):
        col1, col2 = st.columns(2)

        with col1:
            title = st.text_input("任务标题 *", placeholder="请输入任务标题")
            task_type = st.text_input("任务类型", placeholder="如：跟进、拜访、签约")
            priority = st.selectbox("优先级", list(TASK_PRIORITIES.keys()),
                                  format_func=lambda x: TASK_PRIORITIES[x])

        with col2:
            status = st.selectbox("状态", list(TASK_STATUS.keys()),
                                 format_func=lambda x: TASK_STATUS[x])
            due_date = st.date_input("截止日期")
            assigned_to = st.text_input("负责人", placeholder="负责人员")

        description = st.text_area("任务描述", placeholder="详细描述")

        submitted = st.form_submit_button("💾 保存任务", use_container_width=True)

        if submitted:
            if not title:
                st.error("请输入任务标题")
            else:
                task = Task(
                    title=title,
                    description=description,
                    task_type=task_type,
                    priority=priority,
                    status=status,
                    due_date=due_date,
                    assigned_to=assigned_to
                )
                task.save()
                st.success(f"✅ 已添加任务: {title}")
                st.rerun()
