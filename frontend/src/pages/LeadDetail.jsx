import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  ArrowLeft,
  Star,
  Sparkles,
  Send,
  CalendarPlus,
  Building2,
  Mail,
  Phone,
  Globe,
  Tag,
  ChevronRight,
  Clock,
  MessageSquare,
  MailCheck,
  CalendarCheck,
  PhoneCall,
  UserPlus,
  TrendingUp,
  X,
} from 'lucide-react';
import { api } from '../api';
import { showToast } from '../components/Toast';

const STATUS_COLORS = {
  new: 'bg-blue-500/20 text-blue-400 border-blue-500/30',
  contacted: 'bg-yellow-500/20 text-yellow-400 border-yellow-500/30',
  interested: 'bg-green-500/20 text-green-400 border-green-500/30',
  meeting_booked: 'bg-purple-500/20 text-purple-400 border-purple-500/30',
  closed: 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30',
  lost: 'bg-red-500/20 text-red-400 border-red-500/30',
};

const STATUS_LABELS = {
  new: '新建',
  contacted: '已联系',
  interested: '有意向',
  meeting_booked: '已约会议',
  closed: '已成交',
  lost: '已流失',
};

const TIMELINE_ICONS = {
  email_sent: Send,
  email_opened: MailCheck,
  email_replied: MessageSquare,
  meeting_booked: CalendarCheck,
  call_made: PhoneCall,
  lead_created: UserPlus,
  followup: Clock,
  scored: TrendingUp,
};

const TIMELINE_COLORS = {
  email_sent: 'bg-blue-500',
  email_opened: 'bg-green-500',
  email_replied: 'bg-amber-500',
  meeting_booked: 'bg-purple-500',
  call_made: 'bg-cyan-500',
  lead_created: 'bg-gray-500',
  followup: 'bg-yellow-500',
  scored: 'bg-emerald-500',
};

function ScoreGauge({ score }) {
  const radius = 40;
  const circumference = 2 * Math.PI * radius;
  const pct = Math.min(100, Math.max(0, score ?? 0));
  const offset = circumference - (pct / 100) * circumference;
  const color = pct >= 70 ? '#22c55e' : pct >= 40 ? '#eab308' : '#ef4444';

  return (
    <div className="relative w-28 h-28 flex items-center justify-center">
      <svg className="w-28 h-28 -rotate-90" viewBox="0 0 100 100">
        <circle cx="50" cy="50" r={radius} fill="none" stroke="#374151" strokeWidth="8" />
        <circle
          cx="50" cy="50" r={radius} fill="none"
          stroke={color} strokeWidth="8" strokeLinecap="round"
          strokeDasharray={circumference} strokeDashoffset={offset}
          className="transition-all duration-500"
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-2xl font-bold text-white">{score ?? 0}</span>
        <span className="text-[10px] text-gray-400">AI评分</span>
      </div>
    </div>
  );
}

export default function LeadDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [lead, setLead] = useState(null);
  const [timeline, setTimeline] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [enriching, setEnriching] = useState(false);
  const [scoring, setScoring] = useState(false);
  const [showOutreach, setShowOutreach] = useState(false);
  const [showMeeting, setShowMeeting] = useState(false);
  const [outreachForm, setOutreachForm] = useState({ subject: '', body: '' });
  const [meetingForm, setMeetingForm] = useState({ title: '', date: '', time: '', notes: '' });

  const loadLead = async () => {
    try {
      setLoading(true);
      const [leadData, timelineData] = await Promise.allSettled([
        api.leads.get(id),
        api.leads.timeline(id),
      ]);
      if (leadData?.status === 'fulfilled') setLead(leadData.value);
      if (timelineData?.status === 'fulfilled') {
        const raw = timelineData.value;
        setTimeline(Array.isArray(raw) ? raw : raw?.timeline ?? raw?.events ?? []);
      }
    } catch (err) {
      setError(err?.message || '加载线索详情失败');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadLead(); }, [id]);

  const handleEnrich = async () => {
    try {
      setEnriching(true);
      const data = await api.leads.enrich(id);
      setLead({ ...lead, ...data?.lead, enrichment: data?.enrichment ?? data });
      showToast('线索数据已丰富', 'success');
    } catch (err) {
      showToast('丰富数据失败: ' + (err?.message || ''), 'error');
    } finally {
      setEnriching(false);
    }
  };

  const handleScore = async () => {
    try {
      setScoring(true);
      const data = await api.leads.score(id);
      setLead({ ...lead, score: data?.score ?? lead?.score });
      showToast('评分已更新', 'success');
    } catch (err) {
      showToast('评分失败: ' + (err?.message || ''), 'error');
    } finally {
      setScoring(false);
    }
  };

  const handleSendOutreach = async (e) => {
    e.preventDefault();
    try {
      await api.outreach.sendEmail({
        lead_id: id,
        subject: outreachForm.subject,
        body: outreachForm.body,
      });
      showToast('邮件已发送', 'success');
      setShowOutreach(false);
      setOutreachForm({ subject: '', body: '' });
      loadLead();
    } catch (err) {
      showToast('发送失败: ' + (err?.message || ''), 'error');
    }
  };

  const handleBookMeeting = async (e) => {
    e.preventDefault();
    try {
      await api.meetings.create({
        lead_id: id,
        title: meetingForm.title,
        datetime: `${meetingForm.date}T${meetingForm.time}`,
        notes: meetingForm.notes,
      });
      showToast('会议已预约', 'success');
      setShowMeeting(false);
      setMeetingForm({ title: '', date: '', time: '', notes: '' });
      loadLead();
    } catch (err) {
      showToast('预约失败: ' + (err?.message || ''), 'error');
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin w-8 h-8 border-2 border-amber-500 border-t-transparent rounded-full" />
      </div>
    );
  }

  if (error || !lead) {
    return (
      <div className="text-center py-16">
        <p className="text-red-400 mb-4">{error || '线索未找到'}</p>
        <button
          onClick={() => navigate('/leads')}
          className="px-4 py-2 bg-gray-700 text-white rounded-lg text-sm hover:bg-gray-600 transition-colors"
        >
          返回线索列表
        </button>
      </div>
    );
  }

  const enrichment = lead?.enrichment ?? lead?.enrichment_data;
  const hasEnrichment = enrichment && Object.keys(enrichment).length > 0;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center gap-3">
        <button
          onClick={() => navigate('/leads')}
          className="p-2 text-gray-400 hover:text-white rounded-lg hover:bg-gray-700/50 transition-colors"
        >
          <ArrowLeft className="w-5 h-5" />
        </button>
        <div className="flex-1">
          <h2 className="text-xl font-bold text-white">{lead?.company ?? '未知公司'}</h2>
          <p className="text-sm text-gray-400">{lead?.contact_name ?? lead?.contactName ?? '未知联系人'}</p>
        </div>
        <span className={`inline-flex px-3 py-1 rounded-full text-xs font-medium border ${STATUS_COLORS[lead?.status] ?? STATUS_COLORS.new}`}>
          {STATUS_LABELS[lead?.status] ?? STATUS_LABELS.new}
        </span>
      </div>

      {/* Split Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Lead Info */}
        <div className="lg:col-span-1 space-y-4">
          {/* Score Card */}
          <div className="bg-gray-800 border border-gray-700 rounded-xl p-5">
            <div className="flex items-center justify-center mb-4">
              <ScoreGauge score={lead?.score} />
            </div>
            <div className="flex gap-2">
              <button
                onClick={handleScore}
                disabled={scoring}
                className="flex-1 flex items-center justify-center gap-2 px-3 py-2 bg-amber-500/10 border border-amber-500/30 text-amber-400 rounded-lg text-sm hover:bg-amber-500/20 transition-colors disabled:opacity-50"
              >
                <Star className="w-4 h-4" />
                {scoring ? '评分中...' : '评分'}
              </button>
              <button
                onClick={handleEnrich}
                disabled={enriching}
                className="flex-1 flex items-center justify-center gap-2 px-3 py-2 bg-purple-500/10 border border-purple-500/30 text-purple-400 rounded-lg text-sm hover:bg-purple-500/20 transition-colors disabled:opacity-50"
              >
                <Sparkles className="w-4 h-4" />
                {enriching ? '丰富中...' : '丰富'}
              </button>
            </div>
          </div>

          {/* Contact Info */}
          <div className="bg-gray-800 border border-gray-700 rounded-xl p-5 space-y-3">
            <h3 className="text-sm font-semibold text-gray-300 uppercase tracking-wide">联系信息</h3>
            {[
              { icon: Building2, label: '公司', value: lead?.company },
              { icon: Mail, label: '邮箱', value: lead?.email },
              { icon: Phone, label: '电话', value: lead?.phone },
              { icon: Globe, label: '行业', value: lead?.industry },
              { icon: Tag, label: '来源', value: lead?.source },
            ].filter(r => r?.value).map(({ icon: Icon, label, value }) => (
              <div key={label} className="flex items-center gap-3 text-sm">
                <Icon className="w-4 h-4 text-gray-500 shrink-0" />
                <span className="text-gray-400">{label}:</span>
                <span className="text-white">{value}</span>
              </div>
            ))}
          </div>

          {/* Enrichment Data */}
          <div className="bg-gray-800 border border-gray-700 rounded-xl p-5">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-semibold text-gray-300 uppercase tracking-wide">丰富数据</h3>
              {!hasEnrichment && (
                <button
                  onClick={handleEnrich}
                  disabled={enriching}
                  className="text-xs text-purple-400 hover:text-purple-300 transition-colors"
                >
                  {enriching ? '丰富中...' : '点击丰富'}
                </button>
              )}
            </div>
            {hasEnrichment ? (
              <div className="space-y-2">
                {enrichment?.company_size && (
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-400">公司规模</span>
                    <span className="text-white">{enrichment.company_size}</span>
                  </div>
                )}
                {enrichment?.revenue && (
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-400">年收入</span>
                    <span className="text-white">{enrichment.revenue}</span>
                  </div>
                )}
                {enrichment?.tech_stack && (
                  <div className="text-sm">
                    <span className="text-gray-400">技术栈</span>
                    <div className="flex flex-wrap gap-1 mt-1">
                      {(Array.isArray(enrichment.tech_stack) ? enrichment.tech_stack : [enrichment.tech_stack]).map((tech, i) => (
                        <span key={i} className="px-2 py-0.5 bg-gray-700 rounded text-xs text-gray-300">{tech}</span>
                      ))}
                    </div>
                  </div>
                )}
                {enrichment?.location && (
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-400">地区</span>
                    <span className="text-white">{enrichment.location}</span>
                  </div>
                )}
                {enrichment?.website && (
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-400">网站</span>
                    <a href={enrichment.website} target="_blank" rel="noopener noreferrer" className="text-amber-400 hover:underline">{enrichment.website}</a>
                  </div>
                )}
              </div>
            ) : (
              <p className="text-sm text-gray-500">暂无丰富数据。点击"丰富"按钮获取更多公司信息。</p>
            )}
          </div>

          {/* Action Buttons */}
          <div className="space-y-2">
            <button
              onClick={() => setShowOutreach(true)}
              className="w-full flex items-center justify-center gap-2 px-4 py-2.5 bg-amber-500 hover:bg-amber-600 text-black font-medium rounded-lg text-sm transition-colors"
            >
              <Send className="w-4 h-4" />
              发送触达
            </button>
            <button
              onClick={() => setShowMeeting(true)}
              className="w-full flex items-center justify-center gap-2 px-4 py-2.5 bg-gray-700 hover:bg-gray-600 text-white font-medium rounded-lg text-sm transition-colors"
            >
              <CalendarPlus className="w-4 h-4" />
              预约会议
            </button>
          </div>
        </div>

        {/* Right: Activity Timeline */}
        <div className="lg:col-span-2">
          <div className="bg-gray-800 border border-gray-700 rounded-xl p-5">
            <h3 className="text-lg font-semibold text-white mb-5">活动时间线</h3>
            {timeline.length > 0 ? (
              <div className="relative">
                {/* Timeline line */}
                <div className="absolute left-[15px] top-0 bottom-0 w-0.5 bg-gray-700" />
                <div className="space-y-4">
                  {timeline.map((item, i) => {
                    const eventType = item?.event_type ?? item?.type ?? item?.action ?? '';
                    const Icon = TIMELINE_ICONS[eventType] ?? ChevronRight;
                    const dotColor = TIMELINE_COLORS[eventType] ?? 'bg-gray-500';
                    return (
                      <div key={i} className="relative flex gap-4 pl-10">
                        <div className={`absolute left-[7px] top-3 w-[17px] h-[17px] rounded-full ${dotColor} flex items-center justify-center`}>
                          <div className="w-2 h-2 rounded-full bg-white" />
                        </div>
                        <div className="flex-1 bg-gray-700/30 border border-gray-700/50 rounded-lg p-4">
                          <div className="flex items-center gap-2 mb-1">
                            <Icon className="w-4 h-4 text-gray-400" />
                            <span className="text-sm font-medium text-white">
                              {item?.title ?? item?.event ?? item?.action ?? eventType}
                            </span>
                          </div>
                          {item?.description && (
                            <p className="text-sm text-gray-400 mb-2">{item.description}</p>
                          )}
                          <div className="flex items-center gap-3 text-xs text-gray-500">
                            <span>{item?.timestamp ?? item?.time ?? item?.date ?? ''}</span>
                            {item?.channel && <span className="px-1.5 py-0.5 bg-gray-700 rounded">{item.channel}</span>}
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            ) : (
              <div className="text-center py-12 text-gray-500 text-sm">
                暂无活动记录。开始触达后将在此显示。
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Outreach Modal */}
      {showOutreach && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60">
          <div className="bg-gray-800 border border-gray-700 rounded-xl w-full max-w-lg mx-4 p-6">
            <div className="flex items-center justify-between mb-5">
              <h3 className="text-lg font-semibold text-white">发送触达邮件</h3>
              <button onClick={() => setShowOutreach(false)} className="text-gray-400 hover:text-white">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleSendOutreach} className="space-y-4">
              <div>
                <label className="block text-sm text-gray-400 mb-1">收件人</label>
                <input
                  type="text"
                  value={lead?.email ?? ''}
                  disabled
                  className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-gray-400"
                />
              </div>
              <div>
                <label className="block text-sm text-gray-400 mb-1">主题</label>
                <input
                  type="text"
                  value={outreachForm.subject}
                  onChange={(e) => setOutreachForm({ ...outreachForm, subject: e.target.value })}
                  className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                  required
                />
              </div>
              <div>
                <label className="block text-sm text-gray-400 mb-1">正文</label>
                <textarea
                  value={outreachForm.body}
                  onChange={(e) => setOutreachForm({ ...outreachForm, body: e.target.value })}
                  rows={6}
                  className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500 resize-none"
                  required
                />
              </div>
              <div className="flex justify-end gap-3 pt-2">
                <button type="button" onClick={() => setShowOutreach(false)} className="px-4 py-2 text-sm text-gray-400 hover:text-white transition-colors">
                  取消
                </button>
                <button type="submit" className="px-6 py-2 bg-amber-500 hover:bg-amber-600 text-black font-medium rounded-lg text-sm transition-colors">
                  发送
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Meeting Modal */}
      {showMeeting && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60">
          <div className="bg-gray-800 border border-gray-700 rounded-xl w-full max-w-lg mx-4 p-6">
            <div className="flex items-center justify-between mb-5">
              <h3 className="text-lg font-semibold text-white">预约会议</h3>
              <button onClick={() => setShowMeeting(false)} className="text-gray-400 hover:text-white">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleBookMeeting} className="space-y-4">
              <div>
                <label className="block text-sm text-gray-400 mb-1">会议标题</label>
                <input
                  type="text"
                  value={meetingForm.title}
                  onChange={(e) => setMeetingForm({ ...meetingForm, title: e.target.value })}
                  className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                  required
                />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm text-gray-400 mb-1">日期</label>
                  <input
                    type="date"
                    value={meetingForm.date}
                    onChange={(e) => setMeetingForm({ ...meetingForm, date: e.target.value })}
                    className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                    required
                  />
                </div>
                <div>
                  <label className="block text-sm text-gray-400 mb-1">时间</label>
                  <input
                    type="time"
                    value={meetingForm.time}
                    onChange={(e) => setMeetingForm({ ...meetingForm, time: e.target.value })}
                    className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                    required
                  />
                </div>
              </div>
              <div>
                <label className="block text-sm text-gray-400 mb-1">备注</label>
                <textarea
                  value={meetingForm.notes}
                  onChange={(e) => setMeetingForm({ ...meetingForm, notes: e.target.value })}
                  rows={3}
                  className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500 resize-none"
                />
              </div>
              <div className="flex justify-end gap-3 pt-2">
                <button type="button" onClick={() => setShowMeeting(false)} className="px-4 py-2 text-sm text-gray-400 hover:text-white transition-colors">
                  取消
                </button>
                <button type="submit" className="px-6 py-2 bg-amber-500 hover:bg-amber-600 text-black font-medium rounded-lg text-sm transition-colors">
                  预约
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
