# -*- coding: utf-8 -*-
"""
客户管理页面
"""
import streamlit as st
from models.customer import Customer
from core.config import CUSTOMER_LEVELS, CUSTOMER_TYPES


def render():
    """渲染客户管理页面"""

    st.header("👥 客户管理")
    st.divider()

    # 搜索和筛选
    col1, col2 = st.columns([3, 1])

    with col1:
        keyword = st.text_input("🔍 搜索客户", placeholder="输入姓名、邮箱、电话或公司名称")

    with col2:
        level_filter = st.selectbox("客户等级", ["全部"] + list(CUSTOMER_LEVELS.values()))

    # 获取客户列表
    page = st.session_state.get("customer_page", 1)
    page_size = 20

    customers = Customer.get_all(page=page, page_size=page_size, keyword=keyword)
    total_count = Customer.count(keyword=keyword)

    # 显示客户列表
    st.subheader(f"客户列表 (共 {total_count} 个)")

    if customers:
        # 表格显示
        for customer in customers:
            with st.expander(f"📌 {customer.name} - {CUSTOMER_TYPES.get(customer.type, customer.type)}"):
                col1, col2, col3 = st.columns(3)

                with col1:
                    st.write(f"**姓名**: {customer.name}")
                    st.write(f"**邮箱**: {customer.email or '未设置'}")
                    st.write(f"**电话**: {customer.phone or '未设置'}")

                with col2:
                    st.write(f"**公司**: {customer.company or '未设置'}")
                    st.write(f"**等级**: {CUSTOMER_LEVELS.get(customer.level, customer.level)}")
                    st.write(f"**行业**: {customer.industry or '未设置'}")

                with col3:
                    st.write(f"**地址**: {customer.address or '未设置'}")
                    st.write(f"**备注**: {customer.notes or '无'}")

                # 操作按钮
                col_btn1, col_btn2 = st.columns(2)

                with col_btn1:
                    if st.button(f"✏️ 编辑", key=f"edit_{customer.id}"):
                        st.session_state["edit_customer_id"] = customer.id

                with col_btn2:
                    if st.button(f"🗑️ 删除", key=f"delete_{customer.id}"):
                        customer.delete()
                        st.success(f"已删除客户: {customer.name}")
                        st.rerun()

        # 分页
        if total_count > page_size:
            st.divider()
            col_prev, col_info, col_next = st.columns([1, 2, 1])

            with col_prev:
                if page > 1:
                    if st.button("◀ 上一页"):
                        st.session_state["customer_page"] = page - 1
                        st.rerun()

            with col_info:
                st.write(f"第 {page} 页，共 {(total_count + page_size - 1) // page_size} 页")

            with col_next:
                if page * page_size < total_count:
                    if st.button("下一页 ▶"):
                        st.session_state["customer_page"] = page + 1
                        st.rerun()

    else:
        st.info("暂无客户数据，请添加客户")

    st.divider()

    # 添加客户表单
    st.subheader("➕ 添加新客户")

    with st.form("add_customer_form"):
        col1, col2 = st.columns(2)

        with col1:
            name = st.text_input("姓名 *", placeholder="请输入客户姓名")
            email = st.text_input("邮箱", placeholder="example@email.com")
            phone = st.text_input("电话", placeholder="138xxxxxxx")

        with col2:
            company = st.text_input("公司", placeholder="公司名称")
            customer_type = st.selectbox("客户类型", list(CUSTOMER_TYPES.keys()),
                                         format_func=lambda x: CUSTOMER_TYPES[x])
            level = st.selectbox("客户等级", list(CUSTOMER_LEVELS.keys()),
                                format_func=lambda x: CUSTOMER_LEVELS[x])

        industry = st.text_input("行业", placeholder="如：IT、金融、制造等")
        address = st.text_area("地址", placeholder="详细地址")
        notes = st.text_area("备注", placeholder="其他备注信息")

        submitted = st.form_submit_button("💾 保存客户", use_container_width=True)

        if submitted:
            if not name:
                st.error("请输入客户姓名")
            else:
                customer = Customer(
                    name=name,
                    email=email,
                    phone=phone,
                    company=company,
                    type=customer_type,
                    level=level,
                    industry=industry,
                    address=address,
                    notes=notes
                )
                customer.save()
                st.success(f"✅ 已添加客户: {name}")
                st.rerun()
