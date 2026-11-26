# -*- coding: utf-8 -*-
"""
商机管理页面
"""
import streamlit as st
from models.opportunity import Opportunity
from models.customer import Customer
from core.config import OPPORTUNITY_STAGES


def render():
    """渲染商机管理页面"""

    st.header("💼 商机管理")
    st.divider()

    # 搜索和筛选
    col1, col2 = st.columns([3, 1])

    with col1:
        keyword = st.text_input("🔍 搜索商机", placeholder="输入商机名称")

    with col2:
        stage_filter = st.selectbox("商机阶段", ["全部"] + list(OPPORTUNITY_STAGES.values()),
                                   format_func=lambda x: x)

    # 获取商机列表
    page = st.session_state.get("opportunity_page", 1)
    page_size = 20

    # 转换筛选条件
    stage_value = ""
    if stage_filter != "全部":
        for k, v in OPPORTUNITY_STAGES.items():
            if v == stage_filter:
                stage_value = k
                break

    opportunities = Opportunity.get_all(page=page, page_size=page_size, stage=stage_value)
    total_count = Opportunity.count(stage=stage_value)

    # 显示商机列表
    st.subheader(f"商机列表 (共 {total_count} 个)")

    if opportunities:
        for opp in opportunities:
            # 获取关联客户
            customer = Customer.get_by_id(opp.customer_id)
            customer_name = customer.name if customer else "未知客户"

            with st.expander(f"💼 {opp.name} - {OPPORTUNITY_STAGES.get(opp.stage, opp.stage)}"):
                col1, col2, col3 = st.columns(3)

                with col1:
                    st.write(f"**商机名称**: {opp.name}")
                    st.write(f"**关联客户**: {customer_name}")

                with col2:
                    st.write(f"**金额**: ¥{opp.amount:,.2f}")
                    st.write(f"**阶段**: {OPPORTUNITY_STAGES.get(opp.stage, opp.stage)}")

                with col3:
                    st.write(f"**成功率**: {opp.probability}%")
                    if opp.expected_close_date:
                        st.write(f"**预计成交日期**: {opp.expected_close_date}")

                # 操作按钮
                col_btn1, col_btn2 = st.columns(2)

                with col_btn1:
                    if st.button(f"✏️ 编辑", key=f"edit_opp_{opp.id}"):
                        st.session_state["edit_opp_id"] = opp.id

                with col_btn2:
                    if st.button(f"🗑️ 删除", key=f"delete_opp_{opp.id}"):
                        opp.delete()
                        st.success(f"已删除商机: {opp.name}")
                        st.rerun()

        # 分页
        if total_count > page_size:
            st.divider()
            col_prev, col_info, col_next = st.columns([1, 2, 1])

            with col_prev:
                if page > 1:
                    if st.button("◀ 上一页", key="opp_prev"):
                        st.session_state["opportunity_page"] = page - 1
                        st.rerun()

            with col_info:
                st.write(f"第 {page} 页，共 {(total_count + page_size - 1) // page_size} 页")

            with col_next:
                if page * page_size < total_count:
                    if st.button("下一页 ▶", key="opp_next"):
                        st.session_state["opportunity_page"] = page + 1
                        st.rerun()

    else:
        st.info("暂无限数据，请添加商机")

    st.divider()

    # 添加商机表单
    st.subheader("➕ 添加新商机")

    with st.form("add_opportunity_form"):
        col1, col2 = st.columns(2)

        with col1:
            name = st.text_input("商机名称 *", placeholder="请输入商机名称")

            # 获取客户列表
            customers = Customer.get_all(page=1, page_size=100)
            customer_options = {c.id: c.name for c in customers}
            customer_options[0] = "请选择客户"

            customer_id = st.selectbox("关联客户 *", options=list(customer_options.keys()),
                                      format_func=lambda x: customer_options[x])

        with col2:
            stage = st.selectbox("商机阶段", list(OPPORTUNITY_STAGES.keys()),
                                format_func=lambda x: OPPORTUNITY_STAGES[x])
            amount = st.number_input("商机金额 (¥)", min_value=0.0, value=0.0, step=1000.0)
            probability = st.slider("成功率 (%)", 0, 100, 50)

        expected_close_date = st.date_input("预计成交日期")
        notes = st.text_area("备注", placeholder="其他备注信息")

        submitted = st.form_submit_button("💾 保存商机", use_container_width=True)

        if submitted:
            if not name:
                st.error("请输入商机名称")
            elif not customer_id:
                st.error("请选择关联客户")
            else:
                opportunity = Opportunity(
                    name=name,
                    customer_id=customer_id,
                    stage=stage,
                    amount=amount,
                    probability=probability,
                    expected_close_date=expected_close_date,
                    notes=notes
                )
                opportunity.save()
                st.success(f"✅ 已添加商机: {name}")
                st.rerun()
