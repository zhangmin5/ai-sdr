"""Landing page HTML generator for insurance SDR."""


def generate_html(page_data) -> str:
    """Generate a complete responsive HTML landing page from model data."""
    title = getattr(page_data, "title", "")
    slug = getattr(page_data, "slug", "")
    headline = getattr(page_data, "headline", "") or ""
    subheadline = getattr(page_data, "subheadline", "") or ""
    cta_text = getattr(page_data, "cta_text", "") or "立即咨询"
    cta_link = getattr(page_data, "cta_link", "") or "#"
    theme_color = getattr(page_data, "theme_color", "#f59e0b") or "#f59e0b"
    features = getattr(page_data, "features", []) or []
    testimonials = getattr(page_data, "testimonials", []) or []

    # Build features HTML
    features_html = ""
    for feat in features:
        icon = feat.get("icon", "✓")
        feat_title = feat.get("title", "")
        feat_desc = feat.get("desc", "")
        features_html += f"""
        <div style="flex:1;min-width:250px;background:#1e293b;padding:24px;border-radius:12px;margin:8px;">
            <div style="font-size:32px;margin-bottom:8px;">{icon}</div>
            <h3 style="color:#fff;margin:0 0 8px 0;font-size:18px;">{feat_title}</h3>
            <p style="color:#94a3b8;margin:0;font-size:14px;line-height:1.6;">{feat_desc}</p>
        </div>"""

    # Build testimonials HTML
    testimonials_html = ""
    for t in testimonials:
        name = t.get("name", "")
        company = t.get("company", "")
        quote = t.get("quote", "")
        testimonials_html += f"""
        <div style="flex:1;min-width:280px;background:#1e293b;padding:24px;border-radius:12px;margin:8px;">
            <p style="color:#e2e8f0;font-style:italic;margin:0 0 16px 0;font-size:14px;line-height:1.6;">"{quote}"</p>
            <p style="color:{theme_color};margin:0;font-size:14px;font-weight:bold;">{name}</p>
            <p style="color:#64748b;margin:4px 0 0 0;font-size:12px;">{company}</p>
        </div>"""

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>{title} - SalesForge AI</title>
<style>
*{{margin:0;padding:0;box-sizing:border-box;}}
body{{background:#0f172a;color:#fff;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;}}
.container{{max-width:1100px;margin:0 auto;padding:0 20px;}}
.header{{padding:20px 0;border-bottom:1px solid #1e293b;}}
.header h2{{color:{theme_color};font-size:20px;}}
.hero{{padding:80px 0 60px;text-align:center;}}
.hero h1{{font-size:42px;margin-bottom:16px;line-height:1.2;}}
.hero p{{font-size:20px;color:#94a3b8;max-width:600px;margin:0 auto 32px;line-height:1.6;}}
.cta-btn{{display:inline-block;background:{theme_color};color:#000;padding:16px 40px;border-radius:8px;
text-decoration:none;font-size:18px;font-weight:bold;transition:opacity .2s;}}
.cta-btn:hover{{opacity:0.85;}}
.features{{padding:60px 0;}}
.features h2{{text-align:center;font-size:32px;margin-bottom:40px;}}
.features-grid{{display:flex;flex-wrap:wrap;justify-content:center;}}
.testimonials{{padding:60px 0;background:#0c1222;}}
.testimonials h2{{text-align:center;font-size:32px;margin-bottom:40px;}}
.testimonials-grid{{display:flex;flex-wrap:wrap;justify-content:center;}}
.form-section{{padding:60px 0;text-align:center;}}
.form-section h2{{font-size:32px;margin-bottom:24px;}}
.form-box{{max-width:500px;margin:0 auto;background:#1e293b;padding:32px;border-radius:12px;text-align:left;}}
.form-box label{{display:block;color:#94a3b8;font-size:14px;margin-bottom:4px;}}
.form-box input{{width:100%;padding:12px;margin-bottom:16px;background:#0f172a;border:1px solid #334155;
border-radius:6px;color:#fff;font-size:16px;}}
.form-box button{{width:100%;padding:14px;background:{theme_color};color:#000;border:none;border-radius:6px;
font-size:16px;font-weight:bold;cursor:pointer;}}
.footer{{padding:30px 0;text-align:center;color:#475569;border-top:1px solid #1e293b;font-size:14px;}}
@media(max-width:768px){{.hero h1{{font-size:28px;}}.hero p{{font-size:16px;}}}}
</style>
</head>
<body>
<div class="container">
  <div class="header"><h2>SalesForge AI</h2></div>
  <div class="hero">
    <h1>{headline}</h1>
    <p>{subheadline}</p>
    <a href="{cta_link}" class="cta-btn">{cta_text}</a>
  </div>
</div>
{f'''<div class="features"><div class="container"><h2>核心功能</h2><div class="features-grid">{features_html}</div></div></div>''' if features_html else ''}
{f'''<div class="testimonials"><div class="container"><h2>客户评价</h2><div class="testimonials-grid">{testimonials_html}</div></div></div>''' if testimonials_html else ''}
<div class="form-section"><div class="container">
  <h2>获取免费方案</h2>
  <form class="form-box" action="/api/landing-pages/public/{slug}/submit" method="POST">
    <label>姓名</label><input type="text" name="name" required>
    <label>邮箱</label><input type="email" name="email" required>
    <label>电话</label><input type="text" name="phone">
    <label>公司</label><input type="text" name="company">
    <button type="submit">提交咨询</button>
  </form>
</div></div>
<div class="footer"><p>&copy; SalesForge AI - 智能销售开发代表平台</p></div>
</body>
</html>"""


def generate_default_pages() -> list[dict]:
    """Return 3 default landing pages for insurance SDR."""
    return [
        {
            "title": "AI销售助手",
            "slug": "ai-sales-assistant",
            "headline": "AI销售助手，让您的销售团队效率提升300%",
            "subheadline": "通过AI自动化，实现智能客户筛选、个性化消息生成和自动跟进，大幅提升销售转化率。",
            "cta_text": "免费试用",
            "cta_link": "#",
            "features": [
                {"icon": "🤖", "title": "AI智能筛选", "desc": "自动识别高潜力客户，精准匹配销售策略"},
                {"icon": "📧", "title": "个性化消息", "desc": "AI生成定制化销售邮件，提升打开率和回复率"},
                {"icon": "📊", "title": "数据分析", "desc": "实时销售数据看板，智能优化销售策略"},
            ],
            "testimonials": [
                {"name": "张伟", "company": "平安保险", "quote": "使用AI销售助手后，我们的客户转化率提升了45%"},
                {"name": "李芳", "company": "中国人寿", "quote": "节省了大量人工筛选客户的时间，效率提升显著"},
            ],
            "theme_color": "#f59e0b",
            "is_published": True,
        },
        {
            "title": "保险行业方案",
            "slug": "insurance-solution",
            "headline": "专为保险行业定制的AI销售解决方案",
            "subheadline": "深度理解保险业务场景，提供从获客到成交的全流程智能化支持。",
            "cta_text": "了解详情",
            "cta_link": "#",
            "features": [
                {"icon": "🏥", "title": "健康险方案", "desc": "智能匹配客户需求，精准推荐健康险产品"},
                {"icon": "🚗", "title": "车险方案", "desc": "自动化报价和对比，提升车险销售效率"},
                {"icon": "🏠", "title": "财产险方案", "desc": "风险评估智能化，定制财产保障方案"},
            ],
            "testimonials": [
                {"name": "王强", "company": "太平洋保险", "quote": "保险行业方案帮我们实现了数字化转型的关键一步"},
            ],
            "theme_color": "#3b82f6",
            "is_published": True,
        },
        {
            "title": "免费试用",
            "slug": "free-trial",
            "headline": "立即免费试用SalesForge AI",
            "subheadline": "14天免费试用，无需信用卡。体验AI驱动的高效销售流程。",
            "cta_text": "开始试用",
            "cta_link": "#",
            "features": [
                {"icon": "⚡", "title": "快速上手", "desc": "5分钟完成配置，立即开始使用"},
                {"icon": "🔒", "title": "安全可靠", "desc": "企业级数据安全保障，SOC2认证"},
                {"icon": "💡", "title": "专业支持", "desc": "7x24小时技术支持，专属客户经理"},
            ],
            "testimonials": [
                {"name": "陈明", "company": "蚂蚁集团", "quote": "试用第二天就看到了效果，非常推荐"},
            ],
            "theme_color": "#10b981",
            "is_published": True,
        },
    ]
