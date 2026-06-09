import { useState, useEffect } from 'react';
import { Link2, Plus, X, ToggleLeft, ToggleRight, Zap, Clock, Trash2, Edit3 } from 'lucide-react';
import { showToast } from '../components/Toast';
import { api } from '../api';

const WEBHOOK_EVENTS = [
  { value: 'lead.created', label: '线索创建' },
  { value: 'outreach.sent', label: '触达已发送' },
  { value: 'meeting.booked', label: '会议已预约' },
  { value: 'outreach.opened', label: '邮件已打开' },
  { value: 'outreach.replied', label: '已回复' },
];

export default function Webhooks() {
  const [webhooks, setWebhooks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState({ url: '', events: [], active: true });
  const [testResults, setTestResults] = useState({});

  useEffect(() => {
    loadWebhooks();
  }, []);

  const loadWebhooks = async () => {
    try {
      setLoading(true);
      const data = await api.webhooks.list();
      setWebhooks(Array.isArray(data) ? data : []);
    } catch {
      setWebhooks([]);
    } finally {
      setLoading(false);
    }
  };

  const openCreate = () => {
    setEditing(null);
    setForm({ url: '', events: [], active: true });
    setShowModal(true);
  };

  const openEdit = (webhook) => {
    setEditing(webhook?.id);
    setForm({
      url: webhook?.url ?? '',
      events: webhook?.events ?? [],
      active: webhook?.active ?? true,
    });
    setShowModal(true);
  };

  const handleSave = async () => {
    if (!form?.url) {
      showToast('请填写 Webhook URL', 'error');
      return;
    }
    if (!form?.events?.length) {
      showToast('请至少选择一个事件', 'error');
      return;
    }
    try {
      if (editing) {
        await api.webhooks.update(editing, form);
        showToast('Webhook 已更新', 'success');
      } else {
        await api.webhooks.create(form);
        showToast('Webhook 已创建', 'success');
      }
      setShowModal(false);
      loadWebhooks();
    } catch {
      showToast('保存失败', 'error');
    }
  };

  const handleDelete = async (id) => {
    if (!confirm('确定删除此 Webhook？')) return;
    try {
      await api.webhooks.delete(id);
      showToast('已删除', 'success');
      loadWebhooks();
    } catch {
      showToast('删除失败', 'error');
    }
  };

  const handleToggle = async (webhook) => {
    try {
      await api.webhooks.update(webhook?.id, { ...webhook, active: !webhook?.active });
      showToast(webhook?.active ? '已禁用' : '已启用', 'success');
      loadWebhooks();
    } catch {
      showToast('操作失败', 'error');
    }
  };

  const handleTest = async (id) => {
    try {
      setTestResults((p) => ({ ...p, [id]: { loading: true } }));
      const result = await api.webhooks.test(id);
      setTestResults((p) => ({ ...p, [id]: { loading: false, success: true, data: result } }));
      showToast('测试已发送', 'success');
    } catch (err) {
      setTestResults((p) => ({ ...p, [id]: { loading: false, success: false, error: err?.message ?? '测试失败' } }));
      showToast('测试失败', 'error');
    }
  };

  const toggleEvent = (event) => {
    setForm((p) => ({
      ...p,
      events: p?.events?.includes(event) ? p.events.filter((e) => e !== event) : [...(p?.events ?? []), event],
    }));
  };

  const formatTime = (ts) => {
    if (!ts) return '从未';
    try {
      return new Date(ts).toLocaleString('zh-CN');
    } catch {
      return ts;
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-white">Webhook 管理</h2>
          <p className="text-sm text-gray-400">配置事件回调通知</p>
        </div>
        <button onClick={openCreate} className="flex items-center gap-2 px-4 py-2 bg-amber-500 hover:bg-amber-600 text-black font-medium rounded-lg text-sm transition-colors">
          <Plus className="w-4 h-4" />
          创建 Webhook
        </button>
      </div>

      {/* List */}
      {loading ? (
        <div className="text-center py-12 text-gray-400">加载中...</div>
      ) : webhooks?.length === 0 ? (
        <div className="text-center py-16 bg-gray-800/50 rounded-xl border border-gray-700">
          <Link2 className="w-12 h-12 mx-auto text-gray-600 mb-3" />
          <p className="text-gray-400">还没有 Webhook</p>
          <p className="text-gray-500 text-sm">点击上方按钮创建第一个 Webhook</p>
        </div>
      ) : (
        <div className="space-y-4">
          {webhooks?.map?.((webhook) => {
            const testResult = testResults[webhook?.id] ?? {};
            return (
              <div key={webhook?.id} className="bg-gray-800 border border-gray-700 rounded-xl p-5 hover:border-amber-500/20 transition-colors">
                <div className="flex items-start justify-between mb-3">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-3 mb-1">
                      <Link2 className="w-4 h-4 text-amber-400 shrink-0" />
                      <span className="text-sm text-white font-mono truncate">{webhook?.url}</span>
                    </div>
                    <div className="flex items-center gap-2 mt-2">
                      {webhook?.events?.map?.((e) => {
                        const evt = WEBHOOK_EVENTS.find((w) => w.value === e);
                        return (
                          <span key={e} className="px-2 py-0.5 bg-blue-500/10 text-blue-400 rounded text-xs font-medium">
                            {evt?.label ?? e}
                          </span>
                        );
                      })}
                    </div>
                  </div>
                  <div className="flex items-center gap-2 shrink-0 ml-3">
                    <button onClick={() => handleToggle(webhook)} className="p-1.5 hover:bg-gray-700 rounded transition-colors" title={webhook?.active ? '禁用' : '启用'}>
                      {webhook?.active ? (
                        <ToggleRight className="w-6 h-6 text-green-400" />
                      ) : (
                        <ToggleLeft className="w-6 h-6 text-gray-500" />
                      )}
                    </button>
                    <button onClick={() => openEdit(webhook)} className="p-1.5 text-amber-400 hover:bg-amber-500/10 rounded transition-colors">
                      <Edit3 className="w-4 h-4" />
                    </button>
                    <button onClick={() => handleDelete(webhook?.id)} className="p-1.5 text-red-400 hover:bg-red-500/10 rounded transition-colors">
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>

                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2 text-xs text-gray-500">
                    <Clock className="w-3 h-3" />
                    <span>上次触发: {formatTime(webhook?.last_triggered_at)}</span>
                  </div>
                  <button
                    onClick={() => handleTest(webhook?.id)}
                    disabled={testResult?.loading}
                    className="flex items-center gap-1 px-3 py-1.5 bg-purple-500/10 text-purple-400 rounded text-xs hover:bg-purple-500/20 transition-colors disabled:opacity-50"
                  >
                    <Zap className="w-3 h-3" />
                    {testResult?.loading ? '发送中...' : '测试'}
                  </button>
                </div>

                {/* Test result */}
                {testResult && !testResult?.loading && testResult?.data !== undefined && (
                  <div className={`mt-3 p-3 rounded-lg text-xs ${testResult?.success ? 'bg-green-500/10 border border-green-500/20' : 'bg-red-500/10 border border-red-500/20'}`}>
                    <p className={testResult?.success ? 'text-green-400' : 'text-red-400'}>
                      {testResult?.success ? '测试成功' : `测试失败: ${testResult?.error ?? ''}`}
                    </p>
                    {testResult?.success && testResult?.data && (
                      <pre className="mt-1 text-gray-400 overflow-x-auto">{JSON.stringify(testResult.data, null, 2)}</pre>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      {/* Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60">
          <div className="bg-gray-800 border border-gray-700 rounded-xl w-full max-w-lg p-6 mx-4">
            <div className="flex items-center justify-between mb-5">
              <h3 className="text-lg font-semibold text-white">{editing ? '编辑 Webhook' : '创建 Webhook'}</h3>
              <button onClick={() => setShowModal(false)} className="text-gray-400 hover:text-white"><X className="w-5 h-5" /></button>
            </div>

            <div className="space-y-4">
              <div>
                <label className="block text-sm text-gray-400 mb-1">Webhook URL</label>
                <input
                  value={form?.url ?? ''}
                  onChange={(e) => setForm((p) => ({ ...p, url: e.target.value }))}
                  className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white font-mono focus:outline-none focus:border-amber-500"
                  placeholder="https://example.com/webhook"
                />
              </div>
              <div>
                <label className="block text-sm text-gray-400 mb-2">订阅事件</label>
                <div className="space-y-2">
                  {WEBHOOK_EVENTS.map(({ value, label }) => (
                    <label key={value} className="flex items-center gap-3 px-3 py-2 bg-gray-700/30 rounded-lg cursor-pointer hover:bg-gray-700/50 transition-colors">
                      <input
                        type="checkbox"
                        checked={form?.events?.includes(value) ?? false}
                        onChange={() => toggleEvent(value)}
                        className="w-4 h-4 rounded border-gray-600 bg-gray-700 text-amber-500 focus:ring-amber-500 focus:ring-offset-0"
                      />
                      <div>
                        <span className="text-sm text-white">{label}</span>
                        <span className="text-xs text-gray-500 ml-2 font-mono">{value}</span>
                      </div>
                    </label>
                  ))}
                </div>
              </div>
            </div>

            <div className="flex justify-end gap-3 mt-6">
              <button onClick={() => setShowModal(false)} className="px-4 py-2 text-sm text-gray-400 hover:text-white">取消</button>
              <button onClick={handleSave} className="px-6 py-2 bg-amber-500 hover:bg-amber-600 text-black font-medium rounded-lg text-sm">
                {editing ? '保存更改' : '创建'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
