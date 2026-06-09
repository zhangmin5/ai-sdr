import { useState, useEffect } from 'react';
import {
  Plus,
  X,
  Zap,
  Play,
  Trash2,
  Edit2,
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
} from 'lucide-react';
import { api } from '../api';
import { showToast } from '../components/Toast';

const TRIGGER_OPTIONS = [
  { value: 'lead_created', label: '线索创建' },
  { value: 'lead_scored', label: '线索评分' },
  { value: 'email_opened', label: '邮件打开' },
  { value: 'email_replied', label: '邮件回复' },
  { value: 'meeting_booked', label: '会议预约' },
];

const FIELD_OPTIONS = [
  { value: 'score', label: '评分' },
  { value: 'industry', label: '行业' },
  { value: 'company_size', label: '公司规模' },
  { value: 'status', label: '状态' },
  { value: 'source', label: '来源' },
];

const OPERATOR_OPTIONS = [
  { value: '>', label: '大于 (>)' },
  { value: '<', label: '小于 (<)' },
  { value: '>=', label: '大于等于 (>=)' },
  { value: '<=', label: '小于等于 (<=)' },
  { value: '==', label: '等于 (==)' },
  { value: '!=', label: '不等于 (!=)' },
  { value: 'contains', label: '包含' },
];

const ACTION_TYPE_OPTIONS = [
  { value: 'add_to_campaign', label: '加入营销活动' },
  { value: 'send_email', label: '发送邮件' },
  { value: 'update_status', label: '更新状态' },
  { value: 'notify', label: '发送通知' },
];

const emptyRule = {
  name: '',
  trigger: 'lead_created',
  conditions: [{ field: 'score', operator: '>', value: '' }],
  actions: [{ type: 'update_status', params: { status: 'contacted' } }],
  priority: 1,
  enabled: true,
};

export default function Automations() {
  const [rules, setRules] = useState([]);
  const [campaigns, setCampaigns] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [showCreate, setShowCreate] = useState(false);
  const [editingRule, setEditingRule] = useState(null);
  const [form, setForm] = useState({ ...emptyRule });
  const [testResult, setTestResult] = useState(null);
  const [expandedRule, setExpandedRule] = useState(null);

  const loadData = async () => {
    try {
      setLoading(true);
      const [rulesData, campData] = await Promise.allSettled([
        api.automations.list(),
        api.campaigns.list(),
      ]);
      if (rulesData?.status === 'fulfilled') {
        const raw = rulesData.value;
        setRules(Array.isArray(raw) ? raw : raw?.rules ?? raw?.automations ?? []);
      }
      if (campData?.status === 'fulfilled') {
        const raw = campData.value;
        setCampaigns(Array.isArray(raw) ? raw : raw?.campaigns ?? []);
      }
    } catch (err) {
      setError(err?.message || '加载自动化规则失败');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadData(); }, []);

  const openCreate = () => {
    setEditingRule(null);
    setForm({ ...emptyRule, conditions: [{ field: 'score', operator: '>', value: '' }], actions: [{ type: 'update_status', params: { status: 'contacted' } }] });
    setTestResult(null);
    setShowCreate(true);
  };

  const openEdit = (rule) => {
    setEditingRule(rule);
    setForm({
      name: rule?.name ?? '',
      trigger: rule?.trigger ?? 'lead_created',
      conditions: rule?.conditions ?? [{ field: 'score', operator: '>', value: '' }],
      actions: rule?.actions ?? [{ type: 'update_status', params: {} }],
      priority: rule?.priority ?? 1,
      enabled: rule?.enabled ?? true,
    });
    setTestResult(null);
    setShowCreate(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    try {
      if (editingRule) {
        const id = editingRule?.id ?? editingRule?._id;
        await api.automations.update(id, form);
        showToast('规则已更新', 'success');
      } else {
        await api.automations.create(form);
        showToast('规则已创建', 'success');
      }
      setShowCreate(false);
      loadData();
    } catch (err) {
      showToast('保存失败: ' + (err?.message || ''), 'error');
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm('确定删除此规则？')) return;
    try {
      await api.automations.delete(id);
      showToast('规则已删除', 'success');
      loadData();
    } catch (err) {
      showToast('删除失败: ' + (err?.message || ''), 'error');
    }
  };

  const handleToggle = async (rule) => {
    const id = rule?.id ?? rule?._id;
    try {
      await api.automations.toggle(id);
      showToast(rule?.enabled ? '规则已禁用' : '规则已启用', 'success');
      loadData();
    } catch (err) {
      showToast('切换失败: ' + (err?.message || ''), 'error');
    }
  };

  const handleTest = async () => {
    const id = editingRule?.id ?? editingRule?._id;
    if (!id) {
      showToast('请先保存规则再测试', 'info');
      return;
    }
    try {
      const result = await api.automations.test(id, {
        trigger: form.trigger,
        conditions: form.conditions,
      });
      setTestResult(result);
      showToast('测试完成', 'success');
    } catch (err) {
      setTestResult({ success: false, message: err?.message || '测试失败' });
      showToast('测试失败', 'error');
    }
  };

  // Condition helpers
  const addCondition = () => {
    setForm({ ...form, conditions: [...form.conditions, { field: 'score', operator: '>', value: '' }] });
  };

  const removeCondition = (idx) => {
    setForm({ ...form, conditions: form.conditions.filter((_, i) => i !== idx) });
  };

  const updateCondition = (idx, field, value) => {
    const updated = [...form.conditions];
    updated[idx] = { ...updated[idx], [field]: value };
    setForm({ ...form, conditions: updated });
  };

  // Action helpers
  const addAction = () => {
    setForm({ ...form, actions: [...form.actions, { type: 'update_status', params: {} }] });
  };

  const removeAction = (idx) => {
    setForm({ ...form, actions: form.actions.filter((_, i) => i !== idx) });
  };

  const updateAction = (idx, field, value) => {
    const updated = [...form.actions];
    updated[idx] = { ...updated[idx], [field]: value };
    setForm({ ...form, actions: updated });
  };

  const updateActionParam = (idx, key, value) => {
    const updated = [...form.actions];
    updated[idx] = { ...updated[idx], params: { ...updated[idx]?.params, [key]: value } };
    setForm({ ...form, actions: updated });
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin w-8 h-8 border-2 border-amber-500 border-t-transparent rounded-full" />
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
        <h3 className="text-lg font-semibold text-white">自动化规则</h3>
        <button
          onClick={openCreate}
          className="flex items-center gap-2 px-4 py-2.5 bg-amber-500 hover:bg-amber-600 text-black font-medium rounded-lg text-sm transition-colors"
        >
          <Plus className="w-4 h-4" />
          新建规则
        </button>
      </div>

      {/* Rules List */}
      {rules.length === 0 ? (
        <div className="bg-gray-800 border border-gray-700 rounded-xl p-12 text-center text-gray-500 text-sm">
          暂无自动化规则。点击"新建规则"开始创建。
        </div>
      ) : (
        <div className="space-y-3">
          {rules.map((rule) => {
            const id = rule?.id ?? rule?._id;
            const isExpanded = expandedRule === id;
            const triggerLabel = TRIGGER_OPTIONS.find(t => t.value === rule?.trigger)?.label ?? rule?.trigger ?? '未知';
            return (
              <div key={id} className="bg-gray-800 border border-gray-700 rounded-xl overflow-hidden">
                <div
                  className="flex items-center gap-4 p-4 cursor-pointer hover:bg-gray-700/20 transition-colors"
                  onClick={() => setExpandedRule(isExpanded ? null : id)}
                >
                  <div className="p-2 rounded-lg bg-amber-500/10">
                    <Zap className="w-5 h-5 text-amber-400" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <h4 className="text-sm font-medium text-white">{rule?.name ?? '未命名规则'}</h4>
                    <p className="text-xs text-gray-400 mt-0.5">
                      触发: {triggerLabel} · 优先级: {rule?.priority ?? 1} · 条件: {rule?.conditions?.length ?? 0} · 动作: {rule?.actions?.length ?? 0}
                    </p>
                  </div>
                  {/* Toggle switch */}
                  <button
                    onClick={(e) => { e.stopPropagation(); handleToggle(rule); }}
                    className={`relative w-10 h-5 rounded-full transition-colors ${rule?.enabled !== false ? 'bg-amber-500' : 'bg-gray-600'}`}
                  >
                    <span
                      className={`absolute top-0.5 w-4 h-4 rounded-full bg-white shadow transition-transform ${rule?.enabled !== false ? 'left-5' : 'left-0.5'}`}
                    />
                  </button>
                  <button
                    onClick={(e) => { e.stopPropagation(); openEdit(rule); }}
                    className="p-1.5 text-gray-400 hover:text-amber-400 rounded transition-colors"
                  >
                    <Edit2 className="w-4 h-4" />
                  </button>
                  <button
                    onClick={(e) => { e.stopPropagation(); handleDelete(id); }}
                    className="p-1.5 text-gray-400 hover:text-red-400 rounded transition-colors"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                  {isExpanded ? <ChevronUp className="w-4 h-4 text-gray-500" /> : <ChevronDown className="w-4 h-4 text-gray-500" />}
                </div>

                {isExpanded && (
                  <div className="border-t border-gray-700 p-4 space-y-4">
                    <div>
                      <h5 className="text-xs font-medium text-gray-400 uppercase mb-2">条件</h5>
                      <div className="space-y-1">
                        {(rule?.conditions ?? []).map((cond, i) => (
                          <div key={i} className="text-sm text-gray-300 bg-gray-700/30 rounded px-3 py-1.5">
                            <span className="text-amber-400">{FIELD_OPTIONS.find(f => f.value === cond?.field)?.label ?? cond?.field}</span>
                            {' '}
                            <span className="text-gray-500">{cond?.operator}</span>
                            {' '}
                            <span className="text-white">{cond?.value}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                    <div>
                      <h5 className="text-xs font-medium text-gray-400 uppercase mb-2">动作</h5>
                      <div className="space-y-1">
                        {(rule?.actions ?? []).map((action, i) => (
                          <div key={i} className="text-sm text-gray-300 bg-gray-700/30 rounded px-3 py-1.5">
                            <span className="text-blue-400">{ACTION_TYPE_OPTIONS.find(a => a.value === action?.type)?.label ?? action?.type}</span>
                            {action?.params && Object.entries(action.params).map(([k, v]) => (
                              <span key={k}> · {k}: <span className="text-white">{v}</span></span>
                            ))}
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      {/* Create/Edit Modal */}
      {showCreate && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 overflow-auto">
          <div className="bg-gray-800 border border-gray-700 rounded-xl w-full max-w-2xl mx-4 my-8 p-6">
            <div className="flex items-center justify-between mb-5">
              <h3 className="text-lg font-semibold text-white">
                {editingRule ? '编辑规则' : '新建规则'}
              </h3>
              <button onClick={() => setShowCreate(false)} className="text-gray-400 hover:text-white">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleSave} className="space-y-5">
              {/* Name + Trigger */}
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm text-gray-400 mb-1">规则名称</label>
                  <input
                    type="text"
                    value={form.name}
                    onChange={(e) => setForm({ ...form, name: e.target.value })}
                    className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                    required
                  />
                </div>
                <div>
                  <label className="block text-sm text-gray-400 mb-1">触发条件</label>
                  <select
                    value={form.trigger}
                    onChange={(e) => setForm({ ...form, trigger: e.target.value })}
                    className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                  >
                    {TRIGGER_OPTIONS.map(t => <option key={t.value} value={t.value}>{t.label}</option>)}
                  </select>
                </div>
              </div>

              {/* Conditions */}
              <div>
                <div className="flex items-center justify-between mb-2">
                  <label className="text-sm font-medium text-gray-300">条件</label>
                  <button type="button" onClick={addCondition} className="text-xs text-amber-400 hover:text-amber-300">
                    + 添加条件
                  </button>
                </div>
                <div className="space-y-2">
                  {form.conditions.map((cond, i) => (
                    <div key={i} className="flex gap-2 items-center">
                      <select
                        value={cond.field}
                        onChange={(e) => updateCondition(i, 'field', e.target.value)}
                        className="flex-1 px-2 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                      >
                        {FIELD_OPTIONS.map(f => <option key={f.value} value={f.value}>{f.label}</option>)}
                      </select>
                      <select
                        value={cond.operator}
                        onChange={(e) => updateCondition(i, 'operator', e.target.value)}
                        className="w-32 px-2 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                      >
                        {OPERATOR_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
                      </select>
                      <input
                        type="text"
                        value={cond.value}
                        onChange={(e) => updateCondition(i, 'value', e.target.value)}
                        placeholder="值"
                        className="flex-1 px-2 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                      />
                      {form.conditions.length > 1 && (
                        <button type="button" onClick={() => removeCondition(i)} className="p-1 text-gray-400 hover:text-red-400">
                          <X className="w-4 h-4" />
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              </div>

              {/* Actions */}
              <div>
                <div className="flex items-center justify-between mb-2">
                  <label className="text-sm font-medium text-gray-300">动作</label>
                  <button type="button" onClick={addAction} className="text-xs text-amber-400 hover:text-amber-300">
                    + 添加动作
                  </button>
                </div>
                <div className="space-y-3">
                  {form.actions.map((action, i) => (
                    <div key={i} className="bg-gray-700/30 border border-gray-700 rounded-lg p-3 space-y-2">
                      <div className="flex items-center gap-2">
                        <select
                          value={action.type}
                          onChange={(e) => updateAction(i, 'type', e.target.value)}
                          className="flex-1 px-2 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                        >
                          {ACTION_TYPE_OPTIONS.map(a => <option key={a.value} value={a.value}>{a.label}</option>)}
                        </select>
                        {form.actions.length > 1 && (
                          <button type="button" onClick={() => removeAction(i)} className="p-1 text-gray-400 hover:text-red-400">
                            <X className="w-4 h-4" />
                          </button>
                        )}
                      </div>
                      {action.type === 'add_to_campaign' && (
                        <select
                          value={action.params?.campaign_id ?? ''}
                          onChange={(e) => updateActionParam(i, 'campaign_id', e.target.value)}
                          className="w-full px-2 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                        >
                          <option value="">选择营销活动</option>
                          {campaigns.map(c => <option key={c?.id ?? c?._id} value={c?.id ?? c?._id}>{c?.name ?? '未命名'}</option>)}
                        </select>
                      )}
                      {action.type === 'send_email' && (
                        <input
                          type="text"
                          value={action.params?.template_id ?? ''}
                          onChange={(e) => updateActionParam(i, 'template_id', e.target.value)}
                          placeholder="模板ID"
                          className="w-full px-2 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                        />
                      )}
                      {action.type === 'update_status' && (
                        <select
                          value={action.params?.status ?? ''}
                          onChange={(e) => updateActionParam(i, 'status', e.target.value)}
                          className="w-full px-2 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                        >
                          <option value="new">新建</option>
                          <option value="contacted">已联系</option>
                          <option value="interested">有意向</option>
                          <option value="meeting_booked">已约会议</option>
                          <option value="closed">已成交</option>
                          <option value="lost">已流失</option>
                        </select>
                      )}
                      {action.type === 'notify' && (
                        <input
                          type="text"
                          value={action.params?.message ?? ''}
                          onChange={(e) => updateActionParam(i, 'message', e.target.value)}
                          placeholder="通知消息"
                          className="w-full px-2 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                        />
                      )}
                    </div>
                  ))}
                </div>
              </div>

              {/* Priority */}
              <div className="w-32">
                <label className="block text-sm text-gray-400 mb-1">优先级</label>
                <input
                  type="number"
                  min="1"
                  max="100"
                  value={form.priority}
                  onChange={(e) => setForm({ ...form, priority: parseInt(e.target.value) || 1 })}
                  className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                />
              </div>

              {/* Test Result */}
              {testResult && (
                <div className={`p-4 rounded-lg border ${testResult?.success !== false ? 'bg-green-500/10 border-green-500/30' : 'bg-red-500/10 border-red-500/30'}`}>
                  <div className="flex items-center gap-2 mb-1">
                    {testResult?.success !== false ? (
                      <CheckCircle2 className="w-4 h-4 text-green-400" />
                    ) : (
                      <AlertTriangle className="w-4 h-4 text-red-400" />
                    )}
                    <span className={`text-sm font-medium ${testResult?.success !== false ? 'text-green-400' : 'text-red-400'}`}>
                      {testResult?.success !== false ? '测试通过' : '测试失败'}
                    </span>
                  </div>
                  <p className="text-sm text-gray-300">{testResult?.message ?? '测试完成'}</p>
                  {testResult?.matched_actions && (
                    <div className="mt-2 space-y-1">
                      <span className="text-xs text-gray-400">将执行的动作:</span>
                      {testResult.matched_actions.map((a, i) => (
                        <div key={i} className="text-xs text-gray-300">· {ACTION_TYPE_OPTIONS.find(o => o.value === a?.type)?.label ?? a?.type}</div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              <div className="flex justify-between pt-2">
                <button
                  type="button"
                  onClick={handleTest}
                  className="flex items-center gap-2 px-4 py-2 bg-gray-700 hover:bg-gray-600 text-white rounded-lg text-sm transition-colors"
                >
                  <Play className="w-4 h-4" />
                  测试规则
                </button>
                <div className="flex gap-3">
                  <button type="button" onClick={() => setShowCreate(false)} className="px-4 py-2 text-sm text-gray-400 hover:text-white transition-colors">
                    取消
                  </button>
                  <button type="submit" className="px-6 py-2 bg-amber-500 hover:bg-amber-600 text-black font-medium rounded-lg text-sm transition-colors">
                    {editingRule ? '更新' : '创建'}
                  </button>
                </div>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
