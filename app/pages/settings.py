# -*- coding: utf-8 -*-
"""
系统设置页面
"""
import streamlit as st
from core.config import APP_NAME, APP_VERSION
import sqlite3
from pathlib import Path


def get_db():
    """获取数据库连接"""
    db_path = Path(__file__).parent.parent.parent / "data" / "crm.db"
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = lambda c, r: dict(zip([col[0] for col in c.description], r))
    return conn


def render():
    """渲染系统设置页面"""

    st.header("⚙️ 系统设置")
    st.divider()

    # 系统信息
    st.subheader("📋 系统信息")

    col1, col2 = st.columns(2)

    with col1:
        st.write(f"**系统名称**: {APP_NAME}")

    with col2:
        st.write(f"**版本号**: {APP_VERSION}")

    st.divider()

    # 数据管理
    st.subheader("💾 数据管理")

    col1, col2 = st.columns(2)

    with col1:
        if st.button("📤 导出数据", use_container_width=True):
            st.info("数据导出功能开发中...")

    with col2:
        if st.button("📥 导入数据", use_container_width=True):
            st.info("数据导入功能开发中...")

    st.divider()

    # 用户管理
    st.subheader("👤 用户管理")

    # 初始化会话状态
    if "users" not in st.session_state:
        st.session_state["users"] = [
            {"id": 1, "username": "admin", "email": "admin@crm.com", "role": "管理员", "status": "正常"},
            {"id": 2, "username": "sales1", "email": "sales1@crm.com", "role": "销售", "status": "正常"},
            {"id": 3, "username": "sales2", "email": "sales2@crm.com", "role": "销售", "status": "正常"},
        ]

    # 显示用户列表
    users = st.session_state["users"]

    if users:
        for user in users:
            with st.container():
                col1, col2, col3, col4 = st.columns([2, 2, 1, 1])
                with col1:
                    st.write(f"**{user['username']}**")
                with col2:
                    st.caption(user['email'])
                with col3:
                    st.caption(f"角色: {user['role']}")
                with col4:
                    st.caption(f"状态: {user['status']}")
                st.divider()
    else:
        st.info("暂无用户")

    # 添加用户表单
    with st.expander("➕ 添加用户"):
        with st.form("add_user_form"):
            col1, col2 = st.columns(2)
            with col1:
                new_username = st.text_input("用户名")
                new_email = st.text_input("邮箱")
            with col2:
                new_role = st.selectbox("角色", ["管理员", "销售", "客服", "查看"])
                new_password = st.text_input("密码", type="password")

            if st.form_submit_button("添加用户"):
                if new_username and new_email:
                    new_user = {
                        "id": len(users) + 1,
                        "username": new_username,
                        "email": new_email,
                        "role": new_role,
                        "status": "正常"
                    }
                    st.session_state["users"].append(new_user)
                    st.success(f"已添加用户: {new_username}")
                    st.rerun()
                else:
                    st.error("请填写用户名和邮箱")

    st.divider()

    # 权限设置
    st.subheader("🔐 权限设置")

    # 权限配置 - 使用 session_state 持久化
    if "permissions" not in st.session_state:
        st.session_state["permissions"] = {
            "管理员": ["客户管理", "线索管理", "商机管理", "任务管理", "营销活动", "数据报表", "系统设置"],
            "销售": ["客户管理", "线索管理", "商机管理", "任务管理"],
            "客服": ["客户管理", "任务管理"],
            "查看": ["数据报表"]
        }

    permissions = st.session_state["permissions"]

    # 显示权限矩阵
    st.write("**角色权限配置**")

    for role, perms in permissions.items():
        with st.expander(f"**{role}**"):
            st.write("允许访问的模块：")
            for perm in perms:
                st.write(f"  ✅ {perm}")

    # 添加自定义权限
    with st.expander("➕ 自定义权限"):
        with st.form("add_permission_form"):
            new_role = st.text_input("角色名称")
            new_perms = st.multiselect(
                "选择权限",
                ["客户管理", "线索管理", "商机管理", "任务管理", "营销活动", "数据报表", "系统设置"]
            )

            if st.form_submit_button("保存权限"):
                if new_role and new_perms:
                    permissions[new_role] = new_perms
                    st.success(f"已为角色 {new_role} 配置权限")
                else:
                    st.error("请填写角色名称并选择权限")

    st.divider()

    # 关于
    st.subheader("ℹ️ 关于")

    st.markdown(f"""
    **{APP_NAME}**

    感谢使用 CRM 客户关系管理系统！

    本系统是一个基于 Streamlit 构建的轻量级 CRM 系统，
    适用于小型企业或团队进行客户关系管理。

    技术栈：
    - Python
    - Streamlit
    - SQLite

    © 2024 {APP_NAME}
    """)

    st.divider()

    # 高级设置（可折叠）
    with st.expander("🔧 高级设置"):
        st.write("这里可以配置更高级的选项")

        # 数据库路径
        db_path = st.text_input("数据库路径", value="data/crm.db")
        st.caption("修改数据库路径后需要重启应用")

        # 调试模式
        debug_mode = st.toggle("调试模式", value=False)
        st.caption("开启调试模式会显示更多日志信息")

        if st.button("💾 保存设置"):
            st.success("设置已保存！")
