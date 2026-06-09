import { useState, useEffect } from 'react';
import {
  Plus,
  X,
  Trash2,
  Play,
  Pause,
  Mail,
  MessageSquare,
  Phone,
  Users,
  TrendingUp,
} from 'lucide-react';
import { api } from '../api';
import { showToast } from '../components/Toast';

const STATUS_COLORS = {
  active: 'bg-green-500/20 text-green-400 border-green-500/30',
  draft: 'bg-gray-500/20 text-gray-400 border-gray-500/30',
  paused: 'bg-yellow-500/20 text-yellow-400 border-yellow-500/30',
  completed: 'bg-blue-500/20 text-blue-400 border-blue-500/30',
};

const STATUS_LABELS = {
  active: '进行中',
  draft: '草稿',
  paused: '已暂停',
  completed: '已完成',
};

const CHANNEL_ICONS = {
  email: Mail,
  sms: MessageSquare,
  phone: Phone,
  linkedin: Users,
};

const CHANNEL_LABELS = {
  email: '邮件',
  sms: '短信',
  phone: '电话',
  linkedin: '领英',
};

const TONE_LABELS = {
  professional: '专业',
  casual: '随意',
  friendly: '友好',
  urgent: '紧迫',
};

const emptyCampaign = {
  name: '',
  description: '',
  industry_target: '',
  channel: 'email',
  tone: 'professional',
  message_template: '',
};

export default function Campaigns() {
  const [campaigns, setCampaigns] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [showModal, setShowModal] = useState(false);
  const [form, setForm] = useState({ ...emptyCampaign });

  const loadCampaigns = async () => {
    try {
      setLoading(true);
      const data = await api.campaigns.list();
      setCampaigns(Array.isArray(data) ? data : data?.campaigns ?? []);
    } catch (err) {
      setError(err?.message || '加载营销活动失败');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadCampaigns(); }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      await api.campaigns.create(form);
      showToast('营销活动已创建', 'success');
      setShowModal(false);
      setForm({ ...emptyCampaign });
      loadCampaigns();
    } catch (err) {
      setError(err?.message || '创建营销活动失败');
      showToast('创建营销活动失败', 'error');
    }
  };

  const handleToggle = async (campaign) => {
    const id = campaign?.id ?? campaign?._id;
    const newStatus = campaign?.status === 'active' ? 'paused' : 'active';
    try {
      await api.campaigns.update(id, { ...campaign, status: newStatus });
      showToast(newStatus === 'active' ? '营销活动已启动' : '营销活动已暂停', 'info');
      loadCampaigns();
    } catch (err) {
      setError(err?.message || '更新营销活动失败');
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm('确定删除此营销活动？')) return;
    try {
      await api.campaigns.delete(id);
      showToast('营销活动已删除', 'success');
      loadCampaigns();
    } catch (err) {
      setError(err?.message || '删除营销活动失败');
      showToast('删除营销活动失败', 'error');
    }
  };

  return (
    <div className="space-y-4">
      {error && (
        <div className="bg-red-500/10 border border-red-500/30 text-red-400 px-4 py-3 rounded-lg text-sm flex items-center justify-between">
          <span>{error}</span>
          <button onClick={() => setError(null)}><X className="w-4 h-4" /></button>
        </div>
      )}

      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm text-gray-400">{campaigns.length} 个营销活动</p>
        </div>
        <button
          onClick={() => { setForm({ ...emptyCampaign }); setShowModal(true); }}
          className="flex items-center gap-2 px-4 py-2.5 bg-amber-500 hover:bg-amber-600 text-black font-medium rounded-lg text-sm transition-colors"
        >
          <Plus className="w-4 h-4" />
          新建营销活动
        </button>
      </div>

      {/* Campaigns Grid */}
      {loading ? (
        <div className="flex items-center justify-center py-12">
          <div className="animate-spin w-6 h-6 border-2 border-amber-500 border-t-transparent rounded-full" />
        </div>
      ) : campaigns.length === 0 ? (
        <div className="bg-gray-800 border border-gray-700 rounded-xl p-12 text-center">
          <Mail className="w-12 h-12 text-gray-600 mx-auto mb-3" />
          <p className="text-gray-400 text-sm">暂无营销活动。创建第一个营销活动开始触达线索。</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {campaigns.map((campaign) => {
            const id = campaign?.id ?? campaign?._id;
            const ChannelIcon = CHANNEL_ICONS[campaign?.channel] ?? Mail;
            return (
              <div key={id} className="bg-gray-800 border border-gray-700 rounded-xl p-5 hover:border-gray-600 transition-colors">
                <div className="flex items-start justify-between mb-3">
                  <div className="flex items-center gap-2">
                    <ChannelIcon className="w-5 h-5 text-amber-500" />
                    <h3 className="font-semibold text-white">{campaign?.name ?? '未命名'}</h3>
                  </div>
                  <span className={`inline-flex px-2 py-0.5 rounded-full text-xs font-medium border ${STATUS_COLORS[campaign?.status] ?? STATUS_COLORS.draft}`}>
                    {STATUS_LABELS[campaign?.status] ?? STATUS_LABELS.draft}
                  </span>
                </div>

                {campaign?.description && (
                  <p className="text-sm text-gray-400 mb-4 line-clamp-2">{campaign.description}</p>
                )}

                <div className="grid grid-cols-2 gap-3 mb-4">
                  <div className="bg-gray-700/30 rounded-lg px-3 py-2">
                    <p className="text-xs text-gray-500">渠道</p>
                    <p className="text-sm text-gray-300">{CHANNEL_LABELS[campaign?.channel] ?? '邮件'}</p>
                  </div>
                  <div className="bg-gray-700/30 rounded-lg px-3 py-2">
                    <p className="text-xs text-gray-500">语气</p>
                    <p className="text-sm text-gray-300">{TONE_LABELS[campaign?.tone] ?? '专业'}</p>
                  </div>
                  <div className="bg-gray-700/30 rounded-lg px-3 py-2">
                    <p className="text-xs text-gray-500">线索数</p>
                    <p className="text-sm text-gray-300">{campaign?.lead_count ?? campaign?.leadCount ?? 0}</p>
                  </div>
                  <div className="bg-gray-700/30 rounded-lg px-3 py-2">
                    <p className="text-xs text-gray-500">回复率</p>
                    <div className="flex items-center gap-1">
                      <TrendingUp className="w-3 h-3 text-green-400" />
                      <p className="text-sm text-gray-300">{campaign?.response_rate ?? campaign?.responseRate ?? 0}%</p>
                    </div>
                  </div>
                </div>

                {campaign?.industry_target && (
                  <div className="mb-4">
                    <span className="text-xs bg-gray-700 text-gray-300 px-2 py-1 rounded">
                      目标行业: {campaign.industry_target}
                    </span>
                  </div>
                )}

                <div className="flex items-center gap-2 pt-3 border-t border-gray-700">
                  <button
                    onClick={() => handleToggle(campaign)}
                    className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-lg transition-colors bg-gray-700 text-gray-300 hover:bg-gray-600"
                  >
                    {campaign?.status === 'active' ? (
                      <><Pause className="w-3.5 h-3.5" /> 暂停</>
                    ) : (
                      <><Play className="w-3.5 h-3.5" /> 启动</>
                    )}
                  </button>
                  <button
                    onClick={() => handleDelete(id)}
                    className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-lg transition-colors text-gray-400 hover:text-red-400 hover:bg-red-500/10"
                  >
                    <Trash2 className="w-3.5 h-3.5" /> 删除
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Create Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60">
          <div className="bg-gray-800 border border-gray-700 rounded-xl w-full max-w-lg mx-4 p-6 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between mb-5">
              <h3 className="text-lg font-semibold text-white">新建营销活动</h3>
              <button onClick={() => setShowModal(false)} className="text-gray-400 hover:text-white">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="block text-sm text-gray-400 mb-1">活动名称</label>
                <input
                  type="text"
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                  className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                  required
                />
              </div>
              <div>
                <label className="block text-sm text-gray-400 mb-1">描述</label>
                <input
                  type="text"
                  value={form.description}
                  onChange={(e) => setForm({ ...form, description: e.target.value })}
                  className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                />
              </div>
              <div>
                <label className="block text-sm text-gray-400 mb-1">目标行业</label>
                <input
                  type="text"
                  value={form.industry_target}
                  onChange={(e) => setForm({ ...form, industry_target: e.target.value })}
                  placeholder="如：SaaS、医疗健康、金融科技"
                  className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white placeholder-gray-500 focus:outline-none focus:border-amber-500"
                />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm text-gray-400 mb-1">渠道</label>
                  <select
                    value={form.channel}
                    onChange={(e) => setForm({ ...form, channel: e.target.value })}
                    className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                  >
                    <option value="email">邮件</option>
                    <option value="sms">短信</option>
                    <option value="linkedin">领英</option>
                    <option value="phone">电话</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm text-gray-400 mb-1">语气</label>
                  <select
                    value={form.tone}
                    onChange={(e) => setForm({ ...form, tone: e.target.value })}
                    className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                  >
                    <option value="professional">专业</option>
                    <option value="casual">随意</option>
                    <option value="friendly">友好</option>
                    <option value="urgent">紧迫</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="block text-sm text-gray-400 mb-1">消息模板</label>
                <textarea
                  value={form.message_template}
                  onChange={(e) => setForm({ ...form, message_template: e.target.value })}
                  rows={5}
                  placeholder="编写触达消息模板。可使用 {company}、{contact_name}、{industry} 作为变量。"
                  className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white placeholder-gray-500 focus:outline-none focus:border-amber-500 resize-none"
                />
              </div>
              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="px-4 py-2 text-sm text-gray-400 hover:text-white transition-colors"
                >
                  取消
                </button>
                <button
                  type="submit"
                  className="px-6 py-2 bg-amber-500 hover:bg-amber-600 text-black font-medium rounded-lg text-sm transition-colors"
                >
                  创建营销活动
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
