import { useState, useEffect, useRef } from 'react';
import {
  Plus,
  X,
  Lock,
  Edit2,
  Trash2,
  Eye,
  FileText,
  Copy,
} from 'lucide-react';
import { api } from '../api';
import { showToast } from '../components/Toast';

const CATEGORY_MAP = {
  outreach: { label: '触达', color: 'bg-blue-500/20 text-blue-400 border-blue-500/30' },
  followup: { label: '跟进', color: 'bg-amber-500/20 text-amber-400 border-amber-500/30' },
  meeting: { label: '会议邀请', color: 'bg-purple-500/20 text-purple-400 border-purple-500/30' },
  thank_you: { label: '感谢信', color: 'bg-green-500/20 text-green-400 border-green-500/30' },
};

const VARIABLES = [
  { key: 'company_name', label: '公司名称' },
  { key: 'contact_name', label: '联系人' },
  { key: 'industry', label: '行业' },
  { key: 'email', label: '邮箱' },
  { key: 'phone', label: '电话' },
  { key: 'product', label: '产品' },
  { key: 'meeting_time', label: '会议时间' },
  { key: 'sender_name', label: '发送人' },
];

const SAMPLE_DATA = {
  company_name: '示例科技有限公司',
  contact_name: '张经理',
  industry: '金融科技',
  email: 'zhang@example.com',
  phone: '138-0000-0000',
  product: 'SalesForge AI',
  meeting_time: '明天下午3点',
  sender_name: '李明',
};

function renderTemplate(text, data) {
  if (!text) return '';
  return text.replace(/\{(\w+)\}/g, (match, key) => data?.[key] ?? match);
}

export default function Templates() {
  const [templates, setTemplates] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [showEditor, setShowEditor] = useState(false);
  const [editingTemplate, setEditingTemplate] = useState(null);
  const [previewData, setPreviewData] = useState(SAMPLE_DATA);
  const [form, setForm] = useState({
    name: '',
    category: 'outreach',
    subject: '',
    body: '',
    is_builtin: false,
  });
  const bodyRef = useRef(null);

  const loadTemplates = async () => {
    try {
      setLoading(true);
      const data = await api.templates.list();
      const raw = Array.isArray(data) ? data : data?.templates ?? [];
      setTemplates(raw);
    } catch (err) {
      setError(err?.message || '加载模板失败');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadTemplates(); }, []);

  const openCreate = () => {
    setEditingTemplate(null);
    setForm({ name: '', category: 'outreach', subject: '', body: '', is_builtin: false });
    setShowEditor(true);
  };

  const openEdit = (template) => {
    setEditingTemplate(template);
    setForm({
      name: template?.name ?? '',
      category: template?.category ?? 'outreach',
      subject: template?.subject ?? '',
      body: template?.body ?? '',
      is_builtin: template?.is_builtin ?? template?.isBuiltIn ?? false,
    });
    setShowEditor(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    try {
      if (editingTemplate) {
        const id = editingTemplate?.id ?? editingTemplate?._id;
        await api.templates.update(id, form);
        showToast('模板已更新', 'success');
      } else {
        await api.templates.create(form);
        showToast('模板已创建', 'success');
      }
      setShowEditor(false);
      loadTemplates();
    } catch (err) {
      showToast('保存失败: ' + (err?.message || ''), 'error');
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm('确定删除此模板？')) return;
    try {
      await api.templates.delete(id);
      showToast('模板已删除', 'success');
      loadTemplates();
    } catch (err) {
      showToast('删除失败: ' + (err?.message || ''), 'error');
    }
  };

  const insertVariable = (variable) => {
    const tag = `{${variable}}`;
    const el = bodyRef.current;
    if (el) {
      const start = el.selectionStart;
      const end = el.selectionEnd;
      const newBody = form.body.substring(0, start) + tag + form.body.substring(end);
      setForm({ ...form, body: newBody });
      setTimeout(() => { el.selectionStart = el.selectionEnd = start + tag.length; el.focus(); }, 0);
    } else {
      setForm({ ...form, body: form.body + tag });
    }
  };

  const insertVariableSubject = (variable) => {
    const tag = `{${variable}}`;
    setForm({ ...form, subject: form.subject + tag });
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
        <h3 className="text-lg font-semibold text-white">邮件模板</h3>
        <button
          onClick={openCreate}
          className="flex items-center gap-2 px-4 py-2.5 bg-amber-500 hover:bg-amber-600 text-black font-medium rounded-lg text-sm transition-colors"
        >
          <Plus className="w-4 h-4" />
          新建模板
        </button>
      </div>

      {/* Grid */}
      {templates.length === 0 ? (
        <div className="bg-gray-800 border border-gray-700 rounded-xl p-12 text-center text-gray-500 text-sm">
          暂无模板。点击"新建模板"开始创建。
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {templates.map((template) => {
            const id = template?.id ?? template?._id;
            const isBuiltin = template?.is_builtin ?? template?.isBuiltIn ?? false;
            const cat = CATEGORY_MAP[template?.category] ?? CATEGORY_MAP.outreach;
            return (
              <div key={id} className="bg-gray-800 border border-gray-700 rounded-xl p-5 hover:border-gray-600 transition-colors">
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-2">
                    {isBuiltin && <Lock className="w-4 h-4 text-gray-500" />}
                    <h4 className="text-sm font-medium text-white">{template?.name ?? '未命名模板'}</h4>
                  </div>
                  <span className={`px-2 py-0.5 rounded-full text-xs font-medium border ${cat.color}`}>
                    {cat.label}
                  </span>
                </div>
                <p className="text-xs text-gray-400 mb-1 font-medium">
                  {template?.subject ? renderTemplate(template.subject, previewData) : '无主题'}
                </p>
                <p className="text-xs text-gray-500 line-clamp-3 mb-4">
                  {template?.body ? renderTemplate(template.body, previewData) : '无内容'}
                </p>
                <div className="flex items-center justify-between">
                  <span className="text-xs text-gray-500">
                    使用 {template?.usage_count ?? template?.usageCount ?? 0} 次
                  </span>
                  <div className="flex items-center gap-1">
                    {!isBuiltin && (
                      <>
                        <button
                          onClick={() => openEdit(template)}
                          className="p-1.5 text-gray-400 hover:text-amber-400 rounded transition-colors"
                        >
                          <Edit2 className="w-4 h-4" />
                        </button>
                        <button
                          onClick={() => handleDelete(id)}
                          className="p-1.5 text-gray-400 hover:text-red-400 rounded transition-colors"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </>
                    )}
                    <button
                      onClick={() => openEdit(template)}
                      className="p-1.5 text-gray-400 hover:text-blue-400 rounded transition-colors"
                    >
                      <Eye className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Editor Modal */}
      {showEditor && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 overflow-auto">
          <div className="bg-gray-800 border border-gray-700 rounded-xl w-full max-w-4xl mx-4 my-8 p-6">
            <div className="flex items-center justify-between mb-5">
              <h3 className="text-lg font-semibold text-white">
                {editingTemplate ? '编辑模板' : '新建模板'}
              </h3>
              <button onClick={() => setShowEditor(false)} className="text-gray-400 hover:text-white">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleSave} className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm text-gray-400 mb-1">模板名称</label>
                  <input
                    type="text"
                    value={form.name}
                    onChange={(e) => setForm({ ...form, name: e.target.value })}
                    className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                    required
                  />
                </div>
                <div>
                  <label className="block text-sm text-gray-400 mb-1">分类</label>
                  <select
                    value={form.category}
                    onChange={(e) => setForm({ ...form, category: e.target.value })}
                    className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                  >
                    <option value="outreach">触达</option>
                    <option value="followup">跟进</option>
                    <option value="meeting">会议邀请</option>
                    <option value="thank_you">感谢信</option>
                  </select>
                </div>
              </div>

              {/* Variable Picker */}
              <div>
                <label className="block text-sm text-gray-400 mb-2">插入变量</label>
                <div className="flex flex-wrap gap-2">
                  {VARIABLES.map((v) => (
                    <button
                      key={v.key}
                      type="button"
                      onClick={() => insertVariable(v.key)}
                      className="px-2.5 py-1 bg-gray-700 border border-gray-600 rounded-md text-xs text-gray-300 hover:border-amber-500 hover:text-amber-400 transition-colors"
                    >
                      {`{${v.key}}`} - {v.label}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <label className="block text-sm text-gray-400 mb-1">邮件主题</label>
                <div className="flex gap-2">
                  <input
                    type="text"
                    value={form.subject}
                    onChange={(e) => setForm({ ...form, subject: e.target.value })}
                    className="flex-1 px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                    required
                  />
                  <div className="flex gap-1 shrink-0">
                    {VARIABLES.slice(0, 3).map((v) => (
                      <button
                        key={v.key}
                        type="button"
                        onClick={() => insertVariableSubject(v.key)}
                        className="px-2 py-1 bg-gray-700 border border-gray-600 rounded text-xs text-gray-400 hover:text-amber-400"
                        title={v.label}
                      >
                        {`{${v.key}}`}
                      </button>
                    ))}
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                {/* Body Editor */}
                <div>
                  <label className="block text-sm text-gray-400 mb-1">邮件正文</label>
                  <textarea
                    ref={bodyRef}
                    value={form.body}
                    onChange={(e) => setForm({ ...form, body: e.target.value })}
                    rows={12}
                    className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500 resize-none font-mono"
                    required
                  />
                </div>

                {/* Live Preview */}
                <div>
                  <label className="block text-sm text-gray-400 mb-1">实时预览</label>
                  <div className="w-full h-full min-h-[280px] px-3 py-2 bg-gray-900 border border-gray-700 rounded-lg text-sm text-gray-300 overflow-auto">
                    <div className="mb-3 pb-3 border-b border-gray-700">
                      <span className="text-xs text-gray-500">主题: </span>
                      <span className="text-white">{renderTemplate(form.subject, previewData) || '—'}</span>
                    </div>
                    <div className="whitespace-pre-wrap">
                      {renderTemplate(form.body, previewData) || '预览将在此显示...'}
                    </div>
                  </div>
                </div>
              </div>

              <div className="flex justify-end gap-3 pt-2">
                <button type="button" onClick={() => setShowEditor(false)} className="px-4 py-2 text-sm text-gray-400 hover:text-white transition-colors">
                  取消
                </button>
                <button type="submit" className="px-6 py-2 bg-amber-500 hover:bg-amber-600 text-black font-medium rounded-lg text-sm transition-colors">
                  {editingTemplate ? '更新' : '创建'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
