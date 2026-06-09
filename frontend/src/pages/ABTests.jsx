import { useState, useEffect } from 'react';
import {
  Plus,
  X,
  FlaskConical,
  Play,
  Trophy,
  BarChart3,
  ChevronRight,
  Trash2,
  Eye,
} from 'lucide-react';
import { api } from '../api';
import { showToast } from '../components/Toast';

const STATUS_MAP = {
  draft: { label: '草稿', color: 'bg-gray-500/20 text-gray-400 border-gray-500/30' },
  running: { label: '进行中', color: 'bg-blue-500/20 text-blue-400 border-blue-500/30' },
  completed: { label: '已完成', color: 'bg-green-500/20 text-green-400 border-green-500/30' },
};

export default function ABTests() {
  const [tests, setTests] = useState([]);
  const [campaigns, setCampaigns] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [showCreate, setShowCreate] = useState(false);
  const [selectedTest, setSelectedTest] = useState(null);
  const [testResults, setTestResults] = useState(null);
  const [form, setForm] = useState({
    name: '',
    campaign_id: '',
    variants: [
      { name: '变体A', subject: '', body: '' },
      { name: '变体B', subject: '', body: '' },
    ],
  });

  const loadData = async () => {
    try {
      setLoading(true);
      const [testData, campData] = await Promise.allSettled([
        api.abTests.list(),
        api.campaigns.list(),
      ]);
      if (testData?.status === 'fulfilled') {
        const raw = testData.value;
        setTests(Array.isArray(raw) ? raw : raw?.tests ?? []);
      }
      if (campData?.status === 'fulfilled') {
        const raw = campData.value;
        setCampaigns(Array.isArray(raw) ? raw : raw?.campaigns ?? []);
      }
    } catch (err) {
      setError(err?.message || '加载A/B测试失败');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadData(); }, []);

  const openTestDetail = async (test) => {
    setSelectedTest(test);
    try {
      const data = await api.abTests.results(test?.id ?? test?._id);
      setTestResults(data);
    } catch {
      setTestResults(null);
    }
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    try {
      await api.abTests.create(form);
      showToast('A/B测试已创建', 'success');
      setShowCreate(false);
      setForm({ name: '', campaign_id: '', variants: [{ name: '变体A', subject: '', body: '' }, { name: '变体B', subject: '', body: '' }] });
      loadData();
    } catch (err) {
      showToast('创建失败: ' + (err?.message || ''), 'error');
    }
  };

  const handleStart = async (testId) => {
    try {
      await api.abTests.start(testId);
      showToast('测试已启动', 'success');
      loadData();
    } catch (err) {
      showToast('启动失败: ' + (err?.message || ''), 'error');
    }
  };

  const handleSelectWinner = async (testId, variantId) => {
    try {
      await api.abTests.selectWinner(testId, variantId);
      showToast('获胜者已选择', 'success');
      setSelectedTest(null);
      loadData();
    } catch (err) {
      showToast('选择失败: ' + (err?.message || ''), 'error');
    }
  };

  const handleDelete = async (testId) => {
    if (!window.confirm('确定删除此测试？')) return;
    try {
      await api.abTests.delete(testId);
      showToast('测试已删除', 'success');
      if (selectedTest?.id === testId || selectedTest?._id === testId) setSelectedTest(null);
      loadData();
    } catch (err) {
      showToast('删除失败: ' + (err?.message || ''), 'error');
    }
  };

  const addVariant = () => {
    if (form.variants.length < 5) {
      setForm({
        ...form,
        variants: [...form.variants, { name: `变体${String.fromCharCode(65 + form.variants.length)}`, subject: '', body: '' }],
      });
    }
  };

  const removeVariant = (idx) => {
    if (form.variants.length <= 2) return;
    setForm({ ...form, variants: form.variants.filter((_, i) => i !== idx) });
  };

  const updateVariant = (idx, field, value) => {
    const updated = [...form.variants];
    updated[idx] = { ...updated[idx], [field]: value };
    setForm({ ...form, variants: updated });
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin w-8 h-8 border-2 border-amber-500 border-t-transparent rounded-full" />
      </div>
    );
  }

  // Detail view
  if (selectedTest) {
    const testId = selectedTest?.id ?? selectedTest?._id;
    const variants = testResults?.variants ?? selectedTest?.variants ?? [];
    const winnerId = testResults?.winner_id ?? selectedTest?.winner_id;

    return (
      <div className="space-y-6">
        <button
          onClick={() => { setSelectedTest(null); setTestResults(null); }}
          className="text-sm text-amber-400 hover:text-amber-300 flex items-center gap-1"
        >
          ← 返回列表
        </button>

        <div className="flex items-center gap-4">
          <div className="flex-1">
            <h3 className="text-xl font-bold text-white">{selectedTest?.name ?? '测试详情'}</h3>
            <p className="text-sm text-gray-400 mt-1">测试ID: {testId}</p>
          </div>
          <span className={`px-3 py-1 rounded-full text-xs font-medium border ${STATUS_MAP[selectedTest?.status]?.color ?? STATUS_MAP.draft.color}`}>
            {STATUS_MAP[selectedTest?.status]?.label ?? '未知'}
          </span>
          {selectedTest?.status === 'draft' && (
            <button
              onClick={() => handleStart(testId)}
              className="flex items-center gap-2 px-4 py-2 bg-blue-500 hover:bg-blue-600 text-white rounded-lg text-sm transition-colors"
            >
              <Play className="w-4 h-4" />
              启动测试
            </button>
          )}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {variants.map((v, i) => {
            const stats = v?.stats ?? {};
            const sent = stats?.sent ?? 0;
            const opens = stats?.opens ?? 0;
            const replies = stats?.replies ?? 0;
            const meetings = stats?.meetings ?? 0;
            const openRate = sent > 0 ? ((opens / sent) * 100).toFixed(1) : 0;
            const replyRate = sent > 0 ? ((replies / sent) * 100).toFixed(1) : 0;
            const meetingRate = sent > 0 ? ((meetings / sent) * 100).toFixed(1) : 0;
            const isWinner = winnerId && (v?.id === winnerId || v?._id === winnerId);

            return (
              <div
                key={i}
                className={`bg-gray-800 border rounded-xl p-5 ${isWinner ? 'border-amber-500 ring-1 ring-amber-500/30' : 'border-gray-700'}`}
              >
                <div className="flex items-center justify-between mb-4">
                  <h4 className="text-base font-semibold text-white">{v?.name ?? `变体${i + 1}`}</h4>
                  {isWinner && <Trophy className="w-5 h-5 text-amber-400" />}
                </div>

                <div className="space-y-3 mb-4">
                  {[
                    { label: '发送', value: sent, total: sent },
                    { label: '打开', value: opens, total: sent, rate: openRate },
                    { label: '回复', value: replies, total: sent, rate: replyRate },
                    { label: '会议', value: meetings, total: sent, rate: meetingRate },
                  ].map(({ label, value, total, rate }) => (
                    <div key={label}>
                      <div className="flex justify-between text-sm mb-1">
                        <span className="text-gray-400">{label}</span>
                        <span className="text-white">{value}{rate !== undefined ? ` (${rate}%)` : ''}</span>
                      </div>
                      <div className="h-2 bg-gray-700 rounded-full overflow-hidden">
                        <div
                          className="h-full bg-amber-500 rounded-full transition-all"
                          style={{ width: `${total > 0 ? Math.min(100, (value / total) * 100) : 0}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>

                {selectedTest?.status === 'running' && !winnerId && (
                  <button
                    onClick={() => handleSelectWinner(testId, v?.id ?? v?._id)}
                    className="w-full py-2 bg-amber-500/10 border border-amber-500/30 text-amber-400 rounded-lg text-sm hover:bg-amber-500/20 transition-colors"
                  >
                    选择为获胜者
                  </button>
                )}
              </div>
            );
          })}
        </div>

        {testResults?.confidence && (
          <div className="bg-gray-800 border border-gray-700 rounded-xl p-5">
            <div className="flex items-center gap-2 mb-2">
              <BarChart3 className="w-5 h-5 text-amber-400" />
              <h4 className="text-base font-semibold text-white">统计置信度</h4>
            </div>
            <div className="flex items-center gap-4">
              <div className="flex-1 h-3 bg-gray-700 rounded-full overflow-hidden">
                <div
                  className="h-full bg-green-500 rounded-full transition-all"
                  style={{ width: `${Math.min(100, (testResults.confidence ?? 0) * 100)}%` }}
                />
              </div>
              <span className="text-sm text-white font-medium">
                {((testResults.confidence ?? 0) * 100).toFixed(1)}%
              </span>
            </div>
            <p className="text-xs text-gray-400 mt-2">
              {(testResults.confidence ?? 0) >= 0.95
                ? '统计显著性已达成，结果可信度高。'
                : '测试仍在进行中，建议等待更多数据以获得可靠的统计结果。'}
            </p>
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {error && (
        <div className="bg-red-500/10 border border-red-500/30 text-red-400 px-4 py-3 rounded-lg text-sm flex items-center justify-between">
          <span>{error}</span>
          <button onClick={() => setError(null)}><X className="w-4 h-4" /></button>
        </div>
      )}

      <div className="flex items-center justify-between">
        <h3 className="text-lg font-semibold text-white">A/B测试</h3>
        <button
          onClick={() => setShowCreate(true)}
          className="flex items-center gap-2 px-4 py-2.5 bg-amber-500 hover:bg-amber-600 text-black font-medium rounded-lg text-sm transition-colors"
        >
          <Plus className="w-4 h-4" />
          新建测试
        </button>
      </div>

      {/* Tests List */}
      {tests.length === 0 ? (
        <div className="bg-gray-800 border border-gray-700 rounded-xl p-12 text-center text-gray-500 text-sm">
          暂无A/B测试。点击"新建测试"开始创建。
        </div>
      ) : (
        <div className="space-y-3">
          {tests.map((test) => {
            const testId = test?.id ?? test?._id;
            const status = STATUS_MAP[test?.status] ?? STATUS_MAP.draft;
            return (
              <div
                key={testId}
                className="bg-gray-800 border border-gray-700 rounded-xl p-4 hover:border-gray-600 transition-colors cursor-pointer"
                onClick={() => openTestDetail(test)}
              >
                <div className="flex items-center gap-4">
                  <div className="p-2 rounded-lg bg-purple-500/10">
                    <FlaskConical className="w-5 h-5 text-purple-400" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <h4 className="text-sm font-medium text-white">{test?.name ?? '未命名测试'}</h4>
                    <p className="text-xs text-gray-400 mt-0.5">
                      {test?.variants?.length ?? 0} 个变体 · 创建于 {test?.created_at ?? test?.createdAt ?? '—'}
                    </p>
                  </div>
                  <span className={`px-3 py-1 rounded-full text-xs font-medium border ${status.color}`}>
                    {status.label}
                  </span>
                  {(test?.status === 'draft' || !test?.status) && (
                    <button
                      onClick={(e) => { e.stopPropagation(); handleStart(testId); }}
                      className="flex items-center gap-1 px-3 py-1.5 bg-blue-500/10 border border-blue-500/30 text-blue-400 rounded-lg text-xs hover:bg-blue-500/20 transition-colors"
                    >
                      <Play className="w-3 h-3" /> 启动
                    </button>
                  )}
                  <button
                    onClick={(e) => { e.stopPropagation(); handleDelete(testId); }}
                    className="p-1.5 text-gray-400 hover:text-red-400 rounded transition-colors"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                  <ChevronRight className="w-5 h-5 text-gray-500" />
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Create Modal */}
      {showCreate && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 overflow-auto">
          <div className="bg-gray-800 border border-gray-700 rounded-xl w-full max-w-2xl mx-4 my-8 p-6">
            <div className="flex items-center justify-between mb-5">
              <h3 className="text-lg font-semibold text-white">新建A/B测试</h3>
              <button onClick={() => setShowCreate(false)} className="text-gray-400 hover:text-white">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleCreate} className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm text-gray-400 mb-1">测试名称</label>
                  <input
                    type="text"
                    value={form.name}
                    onChange={(e) => setForm({ ...form, name: e.target.value })}
                    className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                    required
                  />
                </div>
                <div>
                  <label className="block text-sm text-gray-400 mb-1">关联营销活动</label>
                  <select
                    value={form.campaign_id}
                    onChange={(e) => setForm({ ...form, campaign_id: e.target.value })}
                    className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                  >
                    <option value="">选择营销活动</option>
                    {campaigns.map((c) => (
                      <option key={c?.id ?? c?._id} value={c?.id ?? c?._id}>{c?.name ?? '未命名'}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <label className="text-sm font-medium text-gray-300">测试变体</label>
                  <button
                    type="button"
                    onClick={addVariant}
                    disabled={form.variants.length >= 5}
                    className="text-xs text-amber-400 hover:text-amber-300 disabled:opacity-50"
                  >
                    + 添加变体
                  </button>
                </div>
                {form.variants.map((v, i) => (
                  <div key={i} className="bg-gray-700/30 border border-gray-700 rounded-lg p-4 space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-medium text-white">{v.name}</span>
                      {form.variants.length > 2 && (
                        <button type="button" onClick={() => removeVariant(i)} className="text-xs text-red-400 hover:text-red-300">
                          删除
                        </button>
                      )}
                    </div>
                    <input
                      type="text"
                      placeholder="邮件主题"
                      value={v.subject}
                      onChange={(e) => updateVariant(i, 'subject', e.target.value)}
                      className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                      required
                    />
                    <textarea
                      placeholder="邮件正文"
                      value={v.body}
                      onChange={(e) => updateVariant(i, 'body', e.target.value)}
                      rows={3}
                      className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500 resize-none"
                      required
                    />
                  </div>
                ))}
              </div>

              <div className="flex justify-end gap-3 pt-2">
                <button type="button" onClick={() => setShowCreate(false)} className="px-4 py-2 text-sm text-gray-400 hover:text-white transition-colors">
                  取消
                </button>
                <button type="submit" className="px-6 py-2 bg-amber-500 hover:bg-amber-600 text-black font-medium rounded-lg text-sm transition-colors">
                  创建
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
