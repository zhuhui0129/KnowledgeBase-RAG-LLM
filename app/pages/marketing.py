# -*- coding: utf-8 -*-
"""
营销活动页面
"""
import streamlit as st
from models.campaign import Campaign
from core.config import CAMPAIGN_TYPES


def render():
    """渲染营销活动页面"""

    st.header("📢 营销活动")
    st.divider()

    # 统计
    col1, col2, col3 = st.columns(3)

    with col1:
        total_campaigns = Campaign.count()
        st.metric("活动总数", total_campaigns)

    with col2:
        active_campaigns = Campaign.count(status="active")
        st.metric("进行中", active_campaigns)

    with col3:
        total_budget = Campaign.get_total_budget()
        st.metric("总预算", f"¥{total_budget:,.0f}")

    st.divider()

    # 获取活动列表
    campaigns = Campaign.get_all(page=1, page_size=20)

    # 显示活动列表
    st.subheader("活动列表")

    if campaigns:
        for campaign in campaigns:
            with st.expander(f"📢 {campaign.name} - {campaign.type}"):
                col1, col2, col3 = st.columns(3)

                with col1:
                    st.write(f"**活动名称**: {campaign.name}")
                    st.write(f"**类型**: {CAMPAIGN_TYPES.get(campaign.type, campaign.type)}")
                    st.write(f"**状态**: {campaign.status}")

                with col2:
                    if campaign.start_date:
                        st.write(f"**开始日期**: {campaign.start_date}")
                    if campaign.end_date:
                        st.write(f"**结束日期**: {campaign.end_date}")
                    st.write(f"**预算**: ¥{campaign.budget:,.0f}" if campaign.budget else "**预算**: 未设置")

                with col3:
                    st.write(f"**目标人数**: {campaign.target_count}")
                    st.write(f"**实际人数**: {campaign.actual_count}")
                    st.write(f"**转化率**: {campaign.conversion_rate}%" if campaign.conversion_rate else "**转化率**: -")

                # 操作按钮
                col_btn1, col_btn2 = st.columns(2)

                with col_btn1:
                    if st.button(f"✏️ 编辑", key=f"edit_camp_{campaign.id}"):
                        st.session_state["edit_campaign_id"] = campaign.id

                with col_btn2:
                    if st.button(f"🗑️ 删除", key=f"delete_camp_{campaign.id}"):
                        campaign.delete()
                        st.success(f"已删除活动: {campaign.name}")
                        st.rerun()

    else:
        st.info("暂无活动数据，请添加活动")

    st.divider()

    # 添加活动表单
    st.subheader("➕ 创建新活动")

    with st.form("add_campaign_form"):
        col1, col2 = st.columns(2)

        with col1:
            name = st.text_input("活动名称 *", placeholder="请输入活动名称")
            campaign_type = st.selectbox("活动类型", list(CAMPAIGN_TYPES.keys()),
                                        format_func=lambda x: CAMPAIGN_TYPES[x])
            status = st.selectbox("状态", ["draft", "active", "completed", "cancelled"],
                                 format_func=lambda x: {"draft": "草稿", "active": "进行中",
                                                        "completed": "已完成", "cancelled": "已取消"}.get(x, x))

        with col2:
            start_date = st.date_input("开始日期")
            end_date = st.date_input("结束日期")
            budget = st.number_input("预算 (¥)", min_value=0.0, value=0.0, step=1000.0)

        target_count = st.number_input("目标人数", min_value=0, value=0, step=10)
        notes = st.text_area("备注", placeholder="其他备注信息")

        submitted = st.form_submit_button("💾 保存活动", use_container_width=True)

        if submitted:
            if not name:
                st.error("请输入活动名称")
            else:
                campaign = Campaign(
                    name=name,
                    type=campaign_type,
                    status=status,
                    start_date=start_date,
                    end_date=end_date,
                    budget=budget,
                    target_count=target_count,
                    notes=notes
                )
                campaign.save()
                st.success(f"✅ 已创建活动: {name}")
                st.rerun()
