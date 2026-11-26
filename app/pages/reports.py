# -*- coding: utf-8 -*-
"""
数据报表页面
"""
import streamlit as st
from datetime import datetime
from models.customer import Customer
from models.lead import Lead
from models.opportunity import Opportunity
from models.campaign import Campaign
from core.config import LEAD_STATUS, CUSTOMER_LEVELS, OPPORTUNITY_STAGES


def render():
    """渲染数据报表页面"""

    st.header("📊 数据报表")
    st.divider()

    # 报表类型选择
    report_type = st.radio(
        "选择报表类型",
        ["销售报表", "客户分析", "营销效果", "转化漏斗"],
        horizontal=True
    )

    st.divider()

    if report_type == "销售报表":
        render_sales_report()
    elif report_type == "客户分析":
        render_customer_report()
    elif report_type == "营销效果":
        render_marketing_report()
    elif report_type == "转化漏斗":
        render_funnel_report()


def render_sales_report():
    """销售报表"""
    st.subheader("💰 销售报表")

    # 核心指标
    col1, col2, col3, col4 = st.columns(4)

    total_opps = Opportunity.count()
    total_amount = Opportunity.get_total_amount()
    won_opps = Opportunity.count(stage="closed_won")
    won_amount = sum([o.amount for o in Opportunity.get_all(stage="closed_won")])

    with col1:
        st.metric("商机总数", total_opps)

    with col2:
        st.metric("商机总金额", f"¥{total_amount:,.0f}")

    with col3:
        st.metric("成交数量", won_opps)

    with col4:
        st.metric("成交金额", f"¥{won_amount:,.0f}")

    st.divider()

    # 商机阶段分布
    stage_data = Opportunity.get_by_stage()

    if stage_data:
        st.subheader("各阶段商机统计")

        import pandas as pd
        data = []
        for stage, info in stage_data.items():
            data.append({
                "阶段": OPPORTUNITY_STAGES.get(stage, stage),
                "数量": info["count"],
                "金额": f"¥{info['total']:,.0f}" if info['total'] else "¥0"
            })

        df = pd.DataFrame(data)
        st.table(df)
    else:
        st.info("暂无商机数据")

    st.divider()
    st.info("更多销售报表功能开发中...")


def render_customer_report():
    """客户分析报表"""
    st.subheader("👥 客户分析")

    # 客户统计
    col1, col2, col3 = st.columns(3)

    total_customers = Customer.count()

    with col1:
        st.metric("客户总数", total_customers)

    with col2:
        # 按等级统计
        from core.database import get_db
        db = get_db()
        level_counts = {}
        for level, name in CUSTOMER_LEVELS.items():
            row = db.fetch_one("SELECT COUNT(*) FROM customers WHERE level=?", (level,))
            count = row[0] if row else 0
            level_counts[name] = count

    with col3:
        # 近期新增
        st.metric("新增客户", "开发中")

    st.divider()

    # 客户等级分布
    st.subheader("客户等级分布")

    from core.database import get_db
    db = get_db()

    level_data = []
    for level, name in CUSTOMER_LEVELS.items():
        row = db.fetch_one("SELECT COUNT(*) FROM customers WHERE level=?", (level,))
        count = row[0] if row else 0
        level_data.append({"等级": name, "数量": count})

    if level_data:
        import pandas as pd
        df = pd.DataFrame(level_data)
        st.bar_chart(df.set_index("等级"))
    else:
        st.info("暂无客户数据")

    st.divider()
    st.info("更多客户分析功能开发中...")


def render_marketing_report():
    """营销效果报表"""
    st.subheader("📢 营销效果")

    # 营销统计
    col1, col2, col3 = st.columns(3)

    total_campaigns = Campaign.count()
    active_campaigns = Campaign.count(status="active")
    total_budget = Campaign.get_total_budget()

    with col1:
        st.metric("活动总数", total_campaigns)

    with col2:
        st.metric("进行中活动", active_campaigns)

    with col3:
        st.metric("总预算", f"¥{total_budget:,.0f}")

    st.divider()

    # 活动列表
    campaigns = Campaign.get_all(page=1, page_size=10)

    if campaigns:
        st.subheader("活动效果")

        import pandas as pd
        data = []
        for campaign in campaigns:
            data.append({
                "活动名称": campaign.name,
                "类型": campaign.type,
                "预算": campaign.budget,
                "目标人数": campaign.target_count,
                "实际人数": campaign.actual_count,
                "转化率": f"{campaign.conversion_rate}%" if campaign.conversion_rate else "-"
            })

        df = pd.DataFrame(data)
        st.table(df)
    else:
        st.info("暂无活动数据")

    st.divider()
    st.info("更多营销分析功能开发中...")


def render_funnel_report():
    """转化漏斗"""
    st.subheader("🔻 销售转化漏斗")

    # 线索转化漏斗
    st.write("### 线索转化漏斗")

    lead_stats = Lead.get_by_status()

    funnel_data = []
    for status, name in [("new", "新建"), ("contacted", "已联系"), ("qualified", "已筛选"),
                          ("converted", "已转化"), ("lost", "已流失")]:
        count = lead_stats.get(status, 0)
        funnel_data.append({"阶段": name, "数量": count})

    if funnel_data:
        import pandas as pd
        df = pd.DataFrame(funnel_data)
        st.table(df)

        # 漏斗图（简化版用柱状图代替）
        st.bar_chart(df.set_index("阶段"))

    st.divider()

    # 商机转化漏斗
    st.write("### 商机转化漏斗")

    opp_stats = Opportunity.get_by_stage()

    opp_funnel_data = []
    for stage, name in [("discovery", "需求发现"), ("proposal", "方案报价"),
                        ("negotiation", "商务谈判"), ("closed_won", "成交"),
                        ("closed_lost", "失败")]:
        info = opp_stats.get(stage, {"count": 0})
        opp_funnel_data.append({"阶段": name, "数量": info["count"]})

    if opp_funnel_data:
        import pandas as pd
        df = pd.DataFrame(opp_funnel_data)
        st.table(df)
        st.bar_chart(df.set_index("阶段"))
    else:
        st.info("暂无商机数据")

    st.divider()
    st.info("更多漏斗分析功能开发中...")
