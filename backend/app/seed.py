"""Seed the database with Chinese insurance/finance industry sample data."""
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Lead, Campaign, OutreachLog, LeadStatus, CampaignStatus
from app.models.template import Template, TemplateCategory


def seed_data(engine):
    """Insert sample data if tables are empty."""
    db = SessionLocal()
    try:
        # Only seed if leads table is empty
        if db.query(Lead).first() is not None:
            return

        # ---- Chinese insurance / finance leads ----
        leads_data = [
            Lead(
                company_name="平安保险",
                contact_name="张伟",
                email="zhangwei@pingan.com",
                phone="13800138001",
                industry="保险",
                source="linkedin",
                score=92.0,
                status=LeadStatus.meeting_booked,
                notes="对AI销售方案很感兴趣，已预约演示",
            ),
            Lead(
                company_name="中国人寿",
                contact_name="李芳",
                email="lifang@chinalife.cn",
                phone="13800138002",
                industry="保险",
                source="referral",
                score=88.0,
                status=LeadStatus.interested,
                notes="通过同行推荐联系",
            ),
            Lead(
                company_name="太平洋保险",
                contact_name="王强",
                email="wangqiang@cpic.com.cn",
                phone="13800138003",
                industry="保险",
                source="website",
                score=75.0,
                status=LeadStatus.contacted,
            ),
            Lead(
                company_name="蚂蚁集团",
                contact_name="陈明",
                email="chenming@antgroup.com",
                phone="13800138004",
                industry="金融",
                source="conference",
                score=95.0,
                status=LeadStatus.interested,
                notes="在金融科技峰会认识，对AI销售有需求",
            ),
            Lead(
                company_name="京东金融",
                contact_name="刘洋",
                email="liuyang@jdjr.com",
                phone="13800138005",
                industry="金融",
                source="cold_call",
                score=70.0,
                status=LeadStatus.contacted,
            ),
            Lead(
                company_name="招商银行",
                contact_name="赵雪",
                email="zhaoxue@cmbchina.com",
                phone="13800138006",
                industry="银行",
                source="linkedin",
                score=90.0,
                status=LeadStatus.meeting_booked,
                notes="信用卡部门负责人，希望提升获客效率",
            ),
            Lead(
                company_name="中信证券",
                contact_name="孙丽",
                email="sunli@citics.com",
                industry="证券",
                source="website",
                score=65.0,
                status=LeadStatus.new,
            ),
            Lead(
                company_name="泰康保险",
                contact_name="周军",
                email="zhoujun@taikang.com",
                phone="13800138008",
                industry="保险",
                source="referral",
                score=82.0,
                status=LeadStatus.interested,
            ),
            Lead(
                company_name="工商银行",
                contact_name="吴静",
                email="wujing@icbc.com.cn",
                phone="13800138009",
                industry="银行",
                source="conference",
                score=85.0,
                status=LeadStatus.contacted,
                notes="数字银行部门关注智能营销方案",
            ),
            Lead(
                company_name="华泰证券",
                contact_name="郑鹏",
                email="zhengpeng@htsc.com",
                industry="证券",
                source="cold_call",
                score=55.0,
                status=LeadStatus.new,
            ),
            Lead(
                company_name="新华保险",
                contact_name="黄丽华",
                email="huanglihua@newchinalife.com",
                phone="13800138011",
                industry="保险",
                source="website",
                score=60.0,
                status=LeadStatus.new,
            ),
            Lead(
                company_name="陆金所",
                contact_name="林小明",
                email="linxiaoming@lu.com",
                phone="13800138012",
                industry="金融",
                source="linkedin",
                score=78.0,
                status=LeadStatus.contacted,
                notes="对AI触达方案有初步了解",
            ),
        ]
        for lead in leads_data:
            db.add(lead)
        db.commit()

        # ---- Sample campaigns ----
        campaigns_data = [
            Campaign(
                name="Q1保险行业触达",
                description="针对保险行业的AI SDR推广活动",
                status=CampaignStatus.active,
                industry_target="保险",
                channel="email",
                message_template="尊敬的{contact_name}，您好！了解到{company_name}在保险领域的深厚积累...",
                tone="professional",
                created_by="admin",
            ),
            Campaign(
                name="金融科技推广",
                description="向金融科技企业推广AI销售解决方案",
                status=CampaignStatus.active,
                industry_target="金融",
                channel="email",
                message_template="{contact_name}您好，我们注意到{company_name}在金融科技方面的创新...",
                tone="professional",
                created_by="admin",
            ),
            Campaign(
                name="银行客户拓展",
                description="面向银行客户的智能营销推广",
                status=CampaignStatus.draft,
                industry_target="银行",
                channel="email",
                tone="professional",
                created_by="admin",
            ),
        ]
        for campaign in campaigns_data:
            db.add(campaign)
        db.commit()

        # ---- Sample outreach logs ----
        outreach_data = [
            OutreachLog(
                lead_id=1,
                campaign_id=1,
                channel="email",
                direction="outbound",
                content="张伟您好！了解到平安保险在保险领域的卓越表现，我们希望与您探讨如何通过AI技术提升销售效率。",
                ai_generated=True,
                opened=True,
                replied=True,
                response_sentiment="positive",
            ),
            OutreachLog(
                lead_id=2,
                campaign_id=1,
                channel="email",
                direction="outbound",
                content="李芳您好！我们了解到中国人寿正在寻求数字化转型的方案...",
                ai_generated=True,
                opened=True,
                replied=False,
            ),
            OutreachLog(
                lead_id=4,
                campaign_id=2,
                channel="email",
                direction="outbound",
                content="陈明您好！蚂蚁集团在金融科技领域的创新令我们印象深刻...",
                ai_generated=True,
                opened=True,
                replied=True,
                response_sentiment="positive",
            ),
            OutreachLog(
                lead_id=5,
                campaign_id=2,
                channel="email",
                direction="outbound",
                content="刘洋您好！京东金融在数字金融领域的探索令人钦佩...",
                ai_generated=True,
                opened=False,
                replied=False,
            ),
            OutreachLog(
                lead_id=6,
                campaign_id=3,
                channel="email",
                direction="outbound",
                content="赵雪您好！招商银行在智能营销方面的需求我们深有了解...",
                ai_generated=True,
                opened=True,
                replied=True,
                response_sentiment="neutral",
            ),
        ]
        for log in outreach_data:
            db.add(log)
        db.commit()

        # ---- Built-in templates for insurance industry ----
        if db.query(Template).first() is None:
            templates_data = [
                Template(
                    name="保险产品推荐信",
                    category=TemplateCategory.outreach,
                    subject="{contact_name}，为{company_name}定制保险方案",
                    body=(
                        "尊敬的{contact_name}，您好！\n\n"
                        "了解到{company_name}在保险领域的深厚积累，我们希望与您探讨如何通过AI技术提升销售效率。\n\n"
                        "我们的AI SDR解决方案已帮助多家保险企业将销售转化率提升40%，同时将获客成本降低60%。\n\n"
                        "不知您是否有15分钟的时间，我们可以做一个简短的方案演示？\n\n"
                        "期待您的回复！\n\n"
                        "SalesForge AI 团队"
                    ),
                    variables=["contact_name", "company_name"],
                    is_default=True,
                ),
                Template(
                    name="跟进提醒",
                    category=TemplateCategory.followup,
                    subject="跟进：{company_name}合作方案",
                    body=(
                        "{contact_name}，希望您一切顺利！\n\n"
                        "上次发送的方案您是否有时间查看？"
                        "如果您有任何问题，我们可以安排一个简短的电话讨论。\n\n"
                        "我们最近帮助同行业客户实现了3周内线索转化率提升35%的成果，"
                        "如果感兴趣，我很乐意分享更多细节。\n\n"
                        "期待您的回复！\n\n"
                        "SalesForge AI 团队"
                    ),
                    variables=["contact_name", "company_name"],
                    is_default=True,
                ),
                Template(
                    name="会议邀请",
                    category=TemplateCategory.meeting_invite,
                    subject="会议邀请：{company_name}AI销售方案演示",
                    body=(
                        "{contact_name}，感谢您的关注！\n\n"
                        "为了更好地了解{company_name}的需求，我想预约一个简短的会议。\n\n"
                        "以下时间您哪个方便：\n"
                        "- 下周二 下午2:00-2:30\n"
                        "- 下周四 上午10:00-10:30\n\n"
                        "届时我们将展示AI SDR如何帮助贵公司提升销售效率。\n\n"
                        "期待与您见面！\n\n"
                        "SalesForge AI 团队"
                    ),
                    variables=["contact_name", "company_name"],
                    is_default=True,
                ),
                Template(
                    name="感谢信",
                    category=TemplateCategory.thank_you,
                    subject="感谢{contact_name}的宝贵时间",
                    body=(
                        "尊敬的{contact_name}，\n\n"
                        "非常感谢您抽出宝贵时间与我们会面。\n\n"
                        "我们讨论了{company_name}在AI销售方面的需求和机会，"
                        "我们将根据您的反馈准备一份定制化的方案。\n\n"
                        "如有任何问题，随时联系我们。\n\n"
                        "祝好！\n\n"
                        "SalesForge AI 团队"
                    ),
                    variables=["contact_name", "company_name"],
                    is_default=True,
                ),
                Template(
                    name="健康险推荐",
                    category=TemplateCategory.outreach,
                    subject="{contact_name}，为{company_name}员工定制的健康保障方案",
                    body=(
                        "尊敬的{contact_name}，您好！\n\n"
                        "了解到{company_name}一直重视员工福利和健康保障，"
                        "我们特别为贵公司准备了一份定制化的团体健康险方案。\n\n"
                        "我们的方案特点：\n"
                        "- 覆盖员工及家属，保障全面\n"
                        "- 保费灵活，可选多种方案\n"
                        "- 理赔便捷，7×24小时在线服务\n\n"
                        "不知您是否有兴趣了解详情？我们可以安排一次简短的沟通。\n\n"
                        "期待您的回复！\n\n"
                        "SalesForge AI 团队"
                    ),
                    variables=["contact_name", "company_name"],
                    is_default=False,
                ),
            ]
            for tpl in templates_data:
                db.add(tpl)
            db.commit()

        print("Seed data inserted successfully.")

        # ---- Default automation rules ----
        from app.models.automation import AutomationRule, TriggerType

        if db.query(AutomationRule).first() is None:
            default_rules = [
                AutomationRule(
                    name="高评分保险客户自动触达",
                    trigger=TriggerType.lead_scored,
                    conditions=[
                        {"field": "score", "operator": ">", "value": 80},
                        {"field": "industry", "operator": "==", "value": "保险"},
                    ],
                    actions=[
                        {"type": "add_to_campaign", "params": {"campaign_id": 1}},
                        {"type": "send_email", "params": {"template": "保险产品推荐信"}},
                    ],
                    is_active=True,
                    priority=10,
                ),
                AutomationRule(
                    name="邮件打开后自动更新状态",
                    trigger=TriggerType.outreach_opened,
                    conditions=[],
                    actions=[
                        {"type": "update_status", "params": {"status": "contacted"}},
                        {"type": "notify", "params": {"message": "Lead opened outreach email"}},
                    ],
                    is_active=True,
                    priority=5,
                ),
                AutomationRule(
                    name="会议预约后发送感谢信",
                    trigger=TriggerType.meeting_booked,
                    conditions=[],
                    actions=[
                        {"type": "send_email", "params": {"template": "感谢信"}},
                        {"type": "update_status", "params": {"status": "meeting_booked"}},
                    ],
                    is_active=True,
                    priority=8,
                ),
            ]
            for rule in default_rules:
                db.add(rule)
            db.commit()

    except Exception as e:
        print(f"Seed error: {e}")
        db.rollback()
    finally:
        db.close()


def seed_new_features(engine_or_db):
    """Seed landing pages, demo team, and sample webhooks."""
    from app.database import SessionLocal
    from app.models.landing_page import LandingPage
    from app.models.team import Team, TeamMember, TeamPlan, TeamMemberRole
    from app.models.webhook import Webhook
    from app.services.landing_page_generator import generate_default_pages

    db = SessionLocal() if engine_or_db is None else SessionLocal()
    try:
        # Only seed if landing pages table is empty
        if db.query(LandingPage).first() is None:
            for page_data in generate_default_pages():
                page = LandingPage(**page_data)
                db.add(page)
            db.commit()
            print("Landing pages seeded.")

        # Seed superadmin user
        from app.models.user import User, UserRole
        from app.services.auth import hash_password
        if db.query(User).filter(User.email == "admin@salesforge.ai").first() is None:
            admin = User(
                email="admin@salesforge.ai",
                hashed_password=hash_password("admin123"),
                full_name="Super Admin",
                role=UserRole.superadmin,
                is_active=True,
            )
            db.add(admin)
            db.commit()
            print("Superadmin user seeded.")

        # Seed demo team
        if db.query(Team).first() is None:
            team = Team(
                name="演示团队",
                slug="demo-team",
                plan=TeamPlan.pro,
                max_members=10,
                max_leads=1000,
            )
            db.add(team)
            db.commit()
            db.refresh(team)

            members = [
                TeamMember(
                    team_id=team.id,
                    user_name="管理员",
                    email="admin@demo.com",
                    role=TeamMemberRole.owner,
                ),
                TeamMember(
                    team_id=team.id,
                    user_name="销售员",
                    email="sales@demo.com",
                    role=TeamMemberRole.member,
                ),
            ]
            for m in members:
                db.add(m)
            db.commit()
            print("Demo team seeded.")

        # Seed sample webhook
        if db.query(Webhook).first() is None:
            wh = Webhook(
                url="https://example.com/webhook",
                events=["lead.created", "outreach.sent"],
                is_active=True,
                secret="wh_secret_demo",
                delivery_logs=[],
            )
            db.add(wh)
            db.commit()
            print("Sample webhook seeded.")

    except Exception as e:
        print(f"Seed new features error: {e}")
        db.rollback()
    finally:
        db.close()
