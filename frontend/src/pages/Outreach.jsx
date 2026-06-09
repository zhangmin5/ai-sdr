import { useState, useEffect } from 'react';
import {
  Search,
  Sparkles,
  Send,
  X,
  Eye,
  MailOpen,
  Reply,
  CheckCircle2,
} from 'lucide-react';
import { api } from '../api';
import { showToast } from '../components/Toast';

const SENTIMENT_LABELS = {
  positive: '积极',
  neutral: '中性',
  negative: '消极',
};

const SENTIMENT_COLORS = {
  positive: 'text-green-400',
  neutral: 'text-gray-400',
  negative: 'text-red-400',
};

const CHANNEL_LABELS = {
  email: '邮件',
  sms: '短信',
  linkedin: '领英',
  phone: '电话',
};

export default function Outreach() {
  const [logs, setLogs] = useState([]);
  const [leads, setLeads] = useState([]);
  const [campaigns, setCampaigns] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [campaignFilter, setCampaignFilter] = useState('');
  const [channelFilter, setChannelFilter] = useState('');

  // Generate message modal state
  const [showGenModal, setShowGenModal] = useState(false);
  const [selectedLead, setSelectedLead] = useState('');
  const [selectedCampaign, setSelectedCampaign] = useState('');
  const [generatedMsg, setGeneratedMsg] = useState('');
  const [generating, setGenerating] = useState(false);
  const [sending, setSending] = useState(false);

  const loadData = async () => {
    try {
      setLoading(true);
      const [logsData, leadsData, campaignsData] = await Promise.allSettled([
        api.outreach.logs(),
        api.leads.list(),
        api.campaigns.list(),
      ]);
      if (logsData?.status === 'fulfilled') {
        const raw = logsData.value;
        setLogs(Array.isArray(raw) ? raw : raw?.logs ?? []);
      }
      if (leadsData?.status === 'fulfilled') {
        const raw = leadsData.value;
        setLeads(Array.isArray(raw) ? raw : raw?.leads ?? []);
      }
      if (campaignsData?.status === 'fulfilled') {
        const raw = campaignsData.value;
        setCampaigns(Array.isArray(raw) ? raw : raw?.campaigns ?? []);
      }
    } catch (err) {
      setError(err?.message || '加载数据失败');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadData(); }, []);

  const handleGenerate = async () => {
    if (!selectedLead || !selectedCampaign) return;
    try {
      setGenerating(true);
      setGeneratedMsg('');
      const result = await api.outreach.generateMessage({
        lead_id: selectedLead,
        campaign_id: selectedCampaign,
      });
      setGeneratedMsg(result?.message ?? result?.content ?? result?.generated_message ?? JSON.stringify(result));
    } catch (err) {
      setError(err?.message || '生成消息失败');
      showToast('生成消息失败', 'error');
    } finally {
      setGenerating(false);
    }
  };

  const handleSend = async () => {
    if (!selectedLead || !selectedCampaign) return;
    try {
      setSending(true);
      await api.outreach.send({
        lead_id: selectedLead,
        campaign_id: selectedCampaign,
        message: generatedMsg,
      });
      showToast('消息已发送', 'success');
      setShowGenModal(false);
      setGeneratedMsg('');
      setSelectedLead('');
      setSelectedCampaign('');
      loadData();
    } catch (err) {
      setError(err?.message || '发送消息失败');
      showToast('发送消息失败', 'error');
    } finally {
      setSending(false);
    }
  };

  const filtered = logs.filter((log) => {
    const matchCampaign = !campaignFilter || (log?.campaign_id ?? log?.campaignId ?? '') === campaignFilter;
    const matchChannel = !channelFilter || (log?.channel ?? '') === channelFilter;
    return matchCampaign && matchChannel;
  });

  return (
    <div className="space-y-4">
      {error && (
        <div className="bg-red-500/10 border border-red-500/30 text-red-400 px-4 py-3 rounded-lg text-sm flex items-center justify-between">
          <span>{error}</span>
          <button onClick={() => setError(null)}><X className="w-4 h-4" /></button>
        </div>
      )}

      {/* Toolbar */}
      <div className="flex flex-wrap gap-3 items-center">
        <select
          value={campaignFilter}
          onChange={(e) => setCampaignFilter(e.target.value)}
          className="px-3 py-2.5 bg-gray-800 border border-gray-700 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
        >
          <option value="">全部营销活动</option>
          {campaigns.map((c) => (
            <option key={c?.id ?? c?._id} value={c?.id ?? c?._id}>
              {c?.name ?? '未命名'}
            </option>
          ))}
        </select>
        <select
          value={channelFilter}
          onChange={(e) => setChannelFilter(e.target.value)}
          className="px-3 py-2.5 bg-gray-800 border border-gray-700 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
        >
          <option value="">全部渠道</option>
          <option value="email">邮件</option>
          <option value="sms">短信</option>
          <option value="linkedin">领英</option>
        </select>
        <div className="flex-1" />
        <button
          onClick={() => { setShowGenModal(true); setGeneratedMsg(''); }}
          className="flex items-center gap-2 px-4 py-2.5 bg-amber-500 hover:bg-amber-600 text-black font-medium rounded-lg text-sm transition-colors"
        >
          <Sparkles className="w-4 h-4" />
          生成消息
        </button>
      </div>

      {/* Logs Table */}
      <div className="bg-gray-800 border border-gray-700 rounded-xl overflow-hidden">
        {loading ? (
          <div className="flex items-center justify-center py-12">
            <div className="animate-spin w-6 h-6 border-2 border-amber-500 border-t-transparent rounded-full" />
          </div>
        ) : filtered.length === 0 ? (
          <div className="text-center py-12 text-gray-500 text-sm">
            暂无触达记录。生成一条消息开始触达线索。
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-700">
                  <th className="text-left px-4 py-3 text-gray-400 font-medium">线索</th>
                  <th className="text-left px-4 py-3 text-gray-400 font-medium hidden md:table-cell">营销活动</th>
                  <th className="text-left px-4 py-3 text-gray-400 font-medium">渠道</th>
                  <th className="text-left px-4 py-3 text-gray-400 font-medium hidden lg:table-cell">内容</th>
                  <th className="text-center px-4 py-3 text-gray-400 font-medium">已发送</th>
                  <th className="text-center px-4 py-3 text-gray-400 font-medium">已打开</th>
                  <th className="text-center px-4 py-3 text-gray-400 font-medium">已回复</th>
                  <th className="text-left px-4 py-3 text-gray-400 font-medium">情感</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((log, i) => (
                  <tr key={log?.id ?? log?._id ?? i} className="border-b border-gray-700/50 hover:bg-gray-700/20">
                    <td className="px-4 py-3 text-white">{log?.lead_name ?? log?.leadName ?? '—'}</td>
                    <td className="px-4 py-3 text-gray-300 hidden md:table-cell">{log?.campaign_name ?? log?.campaignName ?? '—'}</td>
                    <td className="px-4 py-3">
                      <span className="inline-flex items-center gap-1 text-gray-300">
                        {CHANNEL_LABELS[log?.channel] ?? log?.channel ?? '—'}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-gray-400 hidden lg:table-cell max-w-[200px] truncate">
                      {log?.content ?? log?.message ?? '—'}
                    </td>
                    <td className="px-4 py-3 text-center">
                      {log?.sent ?? log?.sent_at ? (
                        <CheckCircle2 className="w-4 h-4 text-green-400 mx-auto" />
                      ) : (
                        <span className="text-gray-600">—</span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-center">
                      {log?.opened ? (
                        <Eye className="w-4 h-4 text-blue-400 mx-auto" />
                      ) : (
                        <span className="text-gray-600">—</span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-center">
                      {log?.replied ? (
                        <Reply className="w-4 h-4 text-amber-400 mx-auto" />
                      ) : (
                        <span className="text-gray-600">—</span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <span className={`text-xs ${SENTIMENT_COLORS[log?.sentiment] ?? 'text-gray-500'}`}>
                        {SENTIMENT_LABELS[log?.sentiment] ?? '—'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Generate Message Modal */}
      {showGenModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60">
          <div className="bg-gray-800 border border-gray-700 rounded-xl w-full max-w-xl mx-4 p-6 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between mb-5">
              <h3 className="text-lg font-semibold text-white flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-amber-500" />
                AI消息生成器
              </h3>
              <button
                onClick={() => { setShowGenModal(false); setGeneratedMsg(''); }}
                className="text-gray-400 hover:text-white"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="space-y-4">
              <div>
                <label className="block text-sm text-gray-400 mb-1">选择线索</label>
                <select
                  value={selectedLead}
                  onChange={(e) => setSelectedLead(e.target.value)}
                  className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                >
                  <option value="">请选择线索...</option>
                  {leads.map((l) => (
                    <option key={l?.id ?? l?._id} value={l?.id ?? l?._id}>
                      {l?.contact_name ?? l?.contactName ?? '未知'} — {l?.company ?? '无公司'}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-sm text-gray-400 mb-1">选择营销活动</label>
                <select
                  value={selectedCampaign}
                  onChange={(e) => setSelectedCampaign(e.target.value)}
                  className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                >
                  <option value="">请选择营销活动...</option>
                  {campaigns.map((c) => (
                    <option key={c?.id ?? c?._id} value={c?.id ?? c?._id}>
                      {c?.name ?? '未命名'}
                    </option>
                  ))}
                </select>
              </div>

              {!generatedMsg ? (
                <button
                  onClick={handleGenerate}
                  disabled={!selectedLead || !selectedCampaign || generating}
                  className="w-full flex items-center justify-center gap-2 px-4 py-3 bg-amber-500 hover:bg-amber-600 disabled:bg-gray-600 disabled:cursor-not-allowed text-black font-medium rounded-lg text-sm transition-colors"
                >
                  {generating ? (
                    <>
                      <div className="animate-spin w-4 h-4 border-2 border-black border-t-transparent rounded-full" />
                      生成中...
                    </>
                  ) : (
                    <>
                      <Sparkles className="w-4 h-4" />
                      生成AI消息
                    </>
                  )}
                </button>
              ) : (
                <>
                  <div>
                    <label className="block text-sm text-gray-400 mb-2">生成的消息</label>
                    <div className="bg-gray-700/50 border border-gray-600 rounded-lg p-4 text-sm text-gray-200 whitespace-pre-wrap">
                      {generatedMsg}
                    </div>
                  </div>
                  <div className="flex gap-3">
                    <button
                      onClick={() => setGeneratedMsg('')}
                      className="flex-1 px-4 py-2.5 text-sm text-gray-400 bg-gray-700 rounded-lg hover:bg-gray-600 transition-colors"
                    >
                      重新生成
                    </button>
                    <button
                      onClick={handleSend}
                      disabled={sending}
                      className="flex-1 flex items-center justify-center gap-2 px-4 py-2.5 bg-green-500 hover:bg-green-600 disabled:bg-gray-600 text-black font-medium rounded-lg text-sm transition-colors"
                    >
                      {sending ? (
                        <>
                          <div className="animate-spin w-4 h-4 border-2 border-black border-t-transparent rounded-full" />
                          发送中...
                        </>
                      ) : (
                        <>
                          <Send className="w-4 h-4" />
                          发送消息
                        </>
                      )}
                    </button>
                  </div>
                </>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
