# -*- coding: utf-8 -*-
"""
销售线索页面
"""
import streamlit as st
from models.lead import Lead
from core.config import LEAD_STATUS, LEAD_SOURCES


def render():
    """渲染销售线索页面"""

    st.header("🎯 销售线索")
    st.divider()

    # 搜索和筛选
    col1, col2, col3 = st.columns([3, 1, 1])

    with col1:
        keyword = st.text_input("🔍 搜索线索", placeholder="输入姓名、邮箱、电话或公司名称")

    with col2:
        status_filter = st.selectbox("线索状态", ["全部"] + list(LEAD_STATUS.values()),
                                     format_func=lambda x: x)

    with col3:
        source_filter = st.selectbox("线索来源", ["全部"] + list(LEAD_SOURCES.values()),
                                     format_func=lambda x: x)

    # 获取线索列表
    page = st.session_state.get("lead_page", 1)
    page_size = 20

    # 转换筛选条件
    status_value = ""
    if status_filter != "全部":
        for k, v in LEAD_STATUS.items():
            if v == status_filter:
                status_value = k
                break

    leads = Lead.get_all(page=page, page_size=page_size, status=status_value, keyword=keyword)
    total_count = Lead.count(status=status_value, keyword=keyword)

    # 显示线索列表
    st.subheader(f"线索列表 (共 {total_count} 个)")

    if leads:
        for lead in leads:
            with st.expander(f"🎯 {lead.name} - {LEAD_STATUS.get(lead.status, lead.status)}"):
                col1, col2, col3 = st.columns(3)

                with col1:
                    st.write(f"**姓名**: {lead.name}")
                    st.write(f"**邮箱**: {lead.email or '未设置'}")
                    st.write(f"**电话**: {lead.phone or '未设置'}")

                with col2:
                    st.write(f"**公司**: {lead.company or '未设置'}")
                    st.write(f"**来源**: {LEAD_SOURCES.get(lead.source, lead.source)}")
                    st.write(f"**状态**: {LEAD_STATUS.get(lead.status, lead.status)}")

                with col3:
                    st.write(f"**负责人**: {lead.assigned_to or '未分配'}")
                    st.write(f"**评分**: {lead.score} 分")
                    st.write(f"**备注**: {lead.notes or '无'}")

                # 操作按钮
                col_btn1, col_btn2, col_btn3 = st.columns(3)

                with col_btn1:
                    if st.button(f"✏️ 编辑", key=f"edit_lead_{lead.id}"):
                        st.session_state["edit_lead_id"] = lead.id

                with col_btn2:
                    if st.button(f"✅ 转为客户", key=f"convert_{lead.id}"):
                        # 转化线索为客户
                        from services.lead_service import LeadService
                        customer_id = LeadService.convert_lead(lead.id, {})
                        if customer_id:
                            st.success(f"✅ 已转化为客户 ID: {customer_id}")
                            st.rerun()

                with col_btn3:
                    if st.button(f"🗑️ 删除", key=f"delete_lead_{lead.id}"):
                        lead.delete()
                        st.success(f"已删除线索: {lead.name}")
                        st.rerun()

        # 分页
        if total_count > page_size:
            st.divider()
            col_prev, col_info, col_next = st.columns([1, 2, 1])

            with col_prev:
                if page > 1:
                    if st.button("◀ 上一页", key="lead_prev"):
                        st.session_state["lead_page"] = page - 1
                        st.rerun()

            with col_info:
                st.write(f"第 {page} 页，共 {(total_count + page_size - 1) // page_size} 页")

            with col_next:
                if page * page_size < total_count:
                    if st.button("下一页 ▶", key="lead_next"):
                        st.session_state["lead_page"] = page + 1
                        st.rerun()

    else:
        st.info("暂无线索数据，请添加线索")

    st.divider()

    # 添加线索表单
    st.subheader("➕ 添加新线索")

    with st.form("add_lead_form"):
        col1, col2 = st.columns(2)

        with col1:
            name = st.text_input("姓名 *", placeholder="请输入联系人姓名")
            email = st.text_input("邮箱", placeholder="example@email.com")
            phone = st.text_input("电话", placeholder="138xxxxxxx")

        with col2:
            company = st.text_input("公司", placeholder="公司名称")
            source = st.selectbox("线索来源", list(LEAD_SOURCES.keys()),
                                 format_func=lambda x: LEAD_SOURCES[x])
            assigned_to = st.text_input("负责人", placeholder="负责跟进的人员")

        notes = st.text_area("备注", placeholder="其他备注信息")

        submitted = st.form_submit_button("💾 保存线索", use_container_width=True)

        if submitted:
            if not name:
                st.error("请输入联系人姓名")
            else:
                lead = Lead(
                    name=name,
                    email=email,
                    phone=phone,
                    company=company,
                    source=source,
                    assigned_to=assigned_to,
                    notes=notes
                )
                lead.save()
                st.success(f"✅ 已添加线索: {name}")
                st.rerun()
