"""AI Engine for message generation, lead scoring, and follow-up scheduling."""
from app.config import settings


class AIEngine:
    """AI service for message generation and lead scoring.

    Works in mock mode when no LLM API key is configured.
    When an API key is available, delegates to the configured provider
    (OpenAI-compatible API via LLM_PROVIDER / LLM_BASE_URL).
    """

    def __init__(self, api_key: str = None, model: str = None):
        self.api_key = api_key if api_key is not None else settings.effective_api_key
        self.model = model or settings.effective_model
        self._client = None

    @property
    def client(self):
        """Lazy-init the OpenAI-compatible client only when an API key is present."""
        if self._client is None and self.api_key:
            from openai import OpenAI

            base_url = settings.LLM_BASE_URL or None
            self._client = OpenAI(api_key=self.api_key, base_url=base_url)
        return self._client

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def generate_outreach_message(
        self,
        lead_info: dict,
        tone: str = "professional",
        channel: str = "email",
        language: str = "zh",
    ) -> str:
        """Generate personalised outreach message for a lead."""
        if self.client:
            return self._call_llm(
                self._build_outreach_prompt(lead_info, tone, channel, language)
            )
        return self._mock_outreach_message(lead_info, tone, channel, language)

    def generate_follow_up(
        self,
        lead_info: dict,
        previous_message: str,
        step: int,
        tone: str = "professional",
    ) -> str:
        """Generate follow-up message referencing the previous contact."""
        if self.client:
            return self._call_llm(
                self._build_followup_prompt(lead_info, previous_message, step, tone)
            )
        return self._mock_followup_message(lead_info, step)

    def generate_meeting_request(
        self,
        lead_info: dict,
        proposed_times: list,
        tone: str = "professional",
    ) -> str:
        """Generate meeting request message with proposed times."""
        if self.client:
            return self._call_llm(
                self._build_meeting_prompt(lead_info, proposed_times, tone)
            )
        return self._mock_meeting_request(lead_info, proposed_times)

    def score_lead(self, lead_info: dict) -> float:
        """Score a lead 0-100 based on available information.

        Scoring rubric:
            company_name  : +20
            contact_name  : +15
            email         : +20
            phone         : +15
            industry      : +10
            high-value industry boost: +20
        """
        score = 0.0
        if lead_info.get("company_name"):
            score += 20
        if lead_info.get("contact_name"):
            score += 15
        if lead_info.get("email"):
            score += 20
        if lead_info.get("phone"):
            score += 15
        if lead_info.get("industry"):
            score += 10
        high_value_industries = [
            "保险", "金融", "insurance", "finance", "banking",
            "地产", "real estate",
        ]
        if (lead_info.get("industry") or "").lower() in [
            i.lower() for i in high_value_industries
        ]:
            score += 20
        return min(score, 100.0)

    # ------------------------------------------------------------------
    # Prompt builders (used when the LLM client is available)
    # ------------------------------------------------------------------

    def _build_outreach_prompt(self, lead_info, tone, channel, language):
        lang_text = "中文" if language == "zh" else "English"
        tone_text = {
            "professional": "专业正式",
            "casual": "轻松友好",
            "aggressive": "直接强势",
        }[tone]
        return (
            f"你是一个AI销售开发代表(SDR)。请用{lang_text}写一封{tone_text}风格的销售触达消息。\n"
            f"\n目标客户信息：\n"
            f"- 公司：{lead_info.get('company_name', '未知')}\n"
            f"- 联系人：{lead_info.get('contact_name', '先生/女士')}\n"
            f"- 行业：{lead_info.get('industry', '未知')}\n"
            f"- 渠道：{channel}\n"
            f"\n要求：\n"
            f"1. 个性化，提到对方公司和行业\n"
            f"2. 简洁有力，不超过200字\n"
            f"3. 包含明确的行动号召(CTA)\n"
            f"4. 不要过度推销，要建立信任"
        )

    def _build_followup_prompt(self, lead_info, previous_message, step, tone):
        return (
            f"你是一个AI销售开发代表(SDR)。这是第{step}次跟进消息。\n"
            f"\n之前的消息：{previous_message}\n"
            f"\n目标客户：{lead_info.get('contact_name', '先生/女士')}，"
            f"{lead_info.get('company_name', '未知')}\n"
            f"\n请写一封简短的跟进消息，不要重复之前的内容，提供新的价值或角度。"
        )

    def _build_meeting_prompt(self, lead_info, proposed_times, tone):
        times_str = "\n".join([f"- {t}" for t in proposed_times])
        return (
            f"请写一封会议邀请消息给{lead_info.get('contact_name', '先生/女士')}。\n"
            f"\n提议的时间：\n{times_str}\n"
            f"\n要求简洁专业，让对方选择方便的时间。"
        )

    # ------------------------------------------------------------------
    # LLM call helper
    # ------------------------------------------------------------------

    def _call_llm(self, prompt: str) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=500,
            temperature=0.7,
        )
        return response.choices[0].message.content

    # ------------------------------------------------------------------
    # Mock implementations (used when no API key is set)
    # ------------------------------------------------------------------

    def _mock_outreach_message(self, lead_info, tone, channel, language):
        company = lead_info.get("company_name", "贵公司")
        contact = lead_info.get("contact_name", "您好")
        industry = lead_info.get("industry", "您的行业")
        if language == "zh":
            return (
                f"{contact}您好！\n\n"
                f"了解到{company}在{industry}领域的卓越表现，"
                f"我们希望与您探讨如何通过AI技术提升销售效率。\n\n"
                f"我们的AI SDR解决方案已帮助多家企业将销售转化率提升40%，"
                f"同时将获客成本降低60%。\n\n"
                f"不知您是否有15分钟的时间，我们可以做一个简短的方案演示？\n\n"
                f"期待您的回复！\n\n"
                f"SalesForge AI 团队"
            )
        return (
            f"Hi {contact},\n\n"
            f"I noticed {company}'s impressive work in {industry}. "
            f"Our AI SDR solution has helped similar companies increase sales "
            f"conversion by 40% while reducing acquisition costs by 60%.\n\n"
            f"Would you have 15 minutes for a quick demo?\n\n"
            f"Best,\nSalesForge AI Team"
        )

    def _mock_followup_message(self, lead_info, step):
        contact = lead_info.get("contact_name", "您好")
        if step == 1:
            return (
                f"{contact}，希望您一切顺利！"
                f"上次发送的方案您是否有时间查看？"
                f"如果您有任何问题，我们可以安排一个简短的电话讨论。"
            )
        return (
            f"{contact}，理解您可能比较忙。"
            f"我想分享一个我们最近帮助同行业客户实现的案例——"
            f"他们在3周内将线索转化率提升了35%。"
            f"如果您感兴趣，我很乐意分享更多细节。"
        )

    def _mock_meeting_request(self, lead_info, proposed_times):
        contact = lead_info.get("contact_name", "您好")
        times_str = (
            "、".join(proposed_times) if proposed_times else "下周二或周四下午"
        )
        return (
            f"{contact}，感谢您的关注！为了更好地了解您的需求，"
            f"我想预约一个简短的会议。以下时间您哪个方便：{times_str}？"
        )
