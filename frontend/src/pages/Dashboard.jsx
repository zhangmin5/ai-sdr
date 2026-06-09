import { useState, useEffect } from 'react';
import {
  Users,
  Megaphone,
  Mail,
  CalendarCheck,
  TrendingUp,
  Activity,
  ArrowUpRight,
  Target,
  MailCheck,
  UserPlus,
  CalendarPlus,
  MessageSquare,
  Phone,
  Sparkles,
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import { api } from '../api';

const COLORS = ['#3b82f6', '#eab308', '#22c55e', '#a855f7', '#10b981'];

const EVENT_ICONS = {
  email_sent: Mail,
  email_opened: MailCheck,
  lead_created: UserPlus,
  meeting_booked: CalendarPlus,
  reply_received: MessageSquare,
  call_made: Phone,
  ai_generated: Sparkles,
};

const EVENT_LABELS = {
  email_sent: '发送邮件',
  email_opened: '邮件已打开',
  lead_created: '新建线索',
  meeting_booked: '已约会议',
  reply_received: '收到回复',
  call_made: '拨打电话',
  ai_generated: 'AI生成内容',
};

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [funnel, setFunnel] = useState([]);
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    async function load() {
      try {
        const [dash, funnelData, eventsData] = await Promise.allSettled([
          api.analytics.dashboard(),
          api.analytics.funnel(),
          api.analytics.events(),
        ]);
        if (dash?.status === 'fulfilled') setData(dash.value);
        if (funnelData?.status === 'fulfilled') setFunnel(funnelData.value || []);
        if (eventsData?.status === 'fulfilled') {
          const raw = eventsData.value;
          setEvents(Array.isArray(raw) ? raw : raw?.events ?? []);
        }
      } catch (err) {
        setError(err?.message || '加载仪表盘数据失败');
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin w-8 h-8 border-2 border-amber-500 border-t-transparent rounded-full" />
      </div>
    );
  }

  const totalLeads = data?.total_leads ?? data?.totalLeads ?? 0;
  const meetingsBooked = data?.meetings_booked ?? data?.meetingsBooked ?? 0;
  const conversionRate = totalLeads > 0 ? ((meetingsBooked / totalLeads) * 100).toFixed(1) : 0;

  const stats = [
    {
      label: '总线索',
      value: totalLeads,
      icon: Users,
      color: 'text-blue-400',
      bg: 'bg-blue-500/10',
    },
    {
      label: '活跃营销',
      value: data?.active_campaigns ?? data?.activeCampaigns ?? 0,
      icon: Megaphone,
      color: 'text-amber-400',
      bg: 'bg-amber-500/10',
    },
    {
      label: '已发送邮件',
      value: data?.emails_sent ?? data?.emailsSent ?? 0,
      icon: Mail,
      color: 'text-purple-400',
      bg: 'bg-purple-500/10',
    },
    {
      label: '已约会议',
      value: meetingsBooked,
      icon: CalendarCheck,
      color: 'text-green-400',
      bg: 'bg-green-500/10',
    },
    {
      label: '转化率',
      value: `${conversionRate}%`,
      icon: Target,
      color: 'text-amber-400',
      bg: 'bg-amber-500/10',
    },
  ];

  const funnelData = Array.isArray(funnel) && funnel.length > 0
    ? funnel
    : [
        { stage: '新建', count: totalLeads },
        { stage: '已联系', count: Math.round(totalLeads * 0.7) },
        { stage: '有意向', count: Math.round(totalLeads * 0.4) },
        { stage: '已约会议', count: meetingsBooked },
        { stage: '已成交', count: Math.round(meetingsBooked * 0.3) },
      ];

  const campaignPerformance = data?.campaign_performance ?? data?.campaignPerformance ?? [];
  const recentEvents = events.slice(0, 10);

  return (
    <div className="space-y-6">
      {error && (
        <div className="bg-red-500/10 border border-red-500/30 text-red-400 px-4 py-3 rounded-lg text-sm">
          {error}
        </div>
      )}

      {/* Stat Cards - responsive grid */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4">
        {stats.map((stat) => (
          <div
            key={stat.label}
            className="bg-gray-800 border border-gray-700 rounded-xl p-5 hover:border-gray-600 transition-colors"
          >
            <div className="flex items-center justify-between mb-3">
              <span className="text-sm text-gray-400">{stat.label}</span>
              <div className={`p-2 rounded-lg ${stat.bg}`}>
                <stat.icon className={`w-5 h-5 ${stat.color}`} />
              </div>
            </div>
            <div className="flex items-end gap-2">
              <span className="text-3xl font-bold text-white">{stat.value}</span>
              <TrendingUp className="w-4 h-4 text-green-400 mb-1" />
            </div>
          </div>
        ))}
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Lead Funnel */}
        <div className="bg-gray-800 border border-gray-700 rounded-xl p-5">
          <h3 className="text-lg font-semibold text-white mb-4">线索漏斗</h3>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={funnelData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="stage" stroke="#9ca3af" fontSize={12} />
              <YAxis stroke="#9ca3af" fontSize={12} />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#1f2937',
                  border: '1px solid #374151',
                  borderRadius: '8px',
                  color: '#fff',
                }}
              />
              <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                {funnelData.map((_, index) => (
                  <Cell key={index} fill={COLORS[index % COLORS.length]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Campaign Performance */}
        <div className="bg-gray-800 border border-gray-700 rounded-xl p-5">
          <h3 className="text-lg font-semibold text-white mb-4">营销效果</h3>
          {campaignPerformance.length > 0 ? (
            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={campaignPerformance}>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                <XAxis dataKey="name" stroke="#9ca3af" fontSize={12} />
                <YAxis stroke="#9ca3af" fontSize={12} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#1f2937',
                    border: '1px solid #374151',
                    borderRadius: '8px',
                    color: '#fff',
                  }}
                />
                <Bar dataKey="response_rate" fill="#f59e0b" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-[280px] text-gray-500 text-sm">
              暂无营销数据。创建营销活动后可查看效果。
            </div>
          )}
        </div>
      </div>

      {/* Recent Activity */}
      <div className="bg-gray-800 border border-gray-700 rounded-xl p-5">
        <div className="flex items-center gap-2 mb-4">
          <Activity className="w-5 h-5 text-amber-500" />
          <h3 className="text-lg font-semibold text-white">最近动态</h3>
        </div>
        {recentEvents.length > 0 ? (
          <div className="space-y-3">
            {recentEvents.map((item, i) => {
              const eventType = item?.event_type ?? item?.type ?? item?.action ?? '';
              const EventIcon = EVENT_ICONS[eventType] ?? Activity;
              return (
                <div
                  key={i}
                  className="flex items-center gap-3 px-4 py-3 bg-gray-700/30 rounded-lg border border-gray-700/50"
                >
                  <div className="p-1.5 rounded-lg bg-gray-700/50 shrink-0">
                    <EventIcon className="w-4 h-4 text-amber-400" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm text-gray-200 truncate">
                      {EVENT_LABELS[eventType] ?? item?.action ?? item?.event ?? item?.message ?? '动态事件'}
                    </p>
                    <p className="text-xs text-gray-500">
                      {item?.lead_name ?? item?.leadName ?? '未知'} — {item?.timestamp ?? item?.time ?? ''}
                    </p>
                  </div>
                  <ArrowUpRight className="w-4 h-4 text-gray-500 shrink-0" />
                </div>
              );
            })}
          </div>
        ) : (
          <div className="text-center py-8 text-gray-500 text-sm">
            暂无最近动态。请先添加线索并创建营销活动。
          </div>
        )}
      </div>
    </div>
  );
}
