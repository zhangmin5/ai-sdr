import { useState, useEffect, useRef } from 'react';
import { Link } from 'react-router-dom';
import {
  Plus,
  Search,
  Upload,
  Edit2,
  Trash2,
  X,
  Download,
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

const SCORE_COLORS = {
  high: 'bg-green-500',
  medium: 'bg-yellow-500',
  low: 'bg-red-500',
};

function getScoreColor(score) {
  if (score >= 70) return SCORE_COLORS.high;
  if (score >= 40) return SCORE_COLORS.medium;
  return SCORE_COLORS.low;
}

const emptyLead = {
  company: '',
  contact_name: '',
  email: '',
  phone: '',
  industry: '',
  score: 50,
  status: 'new',
};

export default function Leads() {
  const [leads, setLeads] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [showModal, setShowModal] = useState(false);
  const [editingLead, setEditingLead] = useState(null);
  const [form, setForm] = useState({ ...emptyLead });
  const fileRef = useRef(null);

  const loadLeads = async () => {
    try {
      setLoading(true);
      const data = await api.leads.list();
      setLeads(Array.isArray(data) ? data : data?.leads ?? []);
    } catch (err) {
      setError(err?.message || '加载线索失败');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadLeads(); }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      if (editingLead) {
        await api.leads.update(editingLead?.id ?? editingLead?._id, form);
        showToast('线索已更新', 'success');
      } else {
        await api.leads.create(form);
        showToast('线索已创建', 'success');
      }
      setShowModal(false);
      setEditingLead(null);
      setForm({ ...emptyLead });
      loadLeads();
    } catch (err) {
      setError(err?.message || '保存线索失败');
      showToast('保存线索失败', 'error');
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm('确定删除此线索？')) return;
    try {
      await api.leads.delete(id);
      showToast('线索已删除', 'success');
      loadLeads();
    } catch (err) {
      setError(err?.message || '删除线索失败');
      showToast('删除线索失败', 'error');
    }
  };

  const handleImport = async (e) => {
    const file = e?.target?.files?.[0];
    if (!file) return;
    const formData = new FormData();
    formData.append('file', file);
    try {
      await api.leads.import(formData);
      showToast('CSV导入成功', 'success');
      loadLeads();
    } catch (err) {
      setError(err?.message || '导入线索失败');
      showToast('导入线索失败', 'error');
    }
  };

  const openEdit = (lead) => {
    setEditingLead(lead);
    setForm({
      company: lead?.company ?? '',
      contact_name: lead?.contact_name ?? lead?.contactName ?? '',
      email: lead?.email ?? '',
      phone: lead?.phone ?? '',
      industry: lead?.industry ?? '',
      score: lead?.score ?? 50,
      status: lead?.status ?? 'new',
    });
    setShowModal(true);
  };

  const openCreate = () => {
    setEditingLead(null);
    setForm({ ...emptyLead });
    setShowModal(true);
  };

  const filtered = leads.filter((lead) => {
    const matchSearch = !search || 
      (lead?.company ?? '').toLowerCase().includes(search.toLowerCase()) ||
      (lead?.contact_name ?? lead?.contactName ?? '').toLowerCase().includes(search.toLowerCase()) ||
      (lead?.email ?? '').toLowerCase().includes(search.toLowerCase());
    const matchStatus = !statusFilter || lead?.status === statusFilter;
    return matchSearch && matchStatus;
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
        <div className="relative flex-1 min-w-[200px]">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-500" />
          <input
            type="text"
            placeholder="搜索线索..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-10 pr-4 py-2.5 bg-gray-800 border border-gray-700 rounded-lg text-sm text-white placeholder-gray-500 focus:outline-none focus:border-amber-500"
          />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="px-3 py-2.5 bg-gray-800 border border-gray-700 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
        >
          <option value="">全部状态</option>
          <option value="new">新建</option>
          <option value="contacted">已联系</option>
          <option value="interested">有意向</option>
          <option value="meeting_booked">已约会议</option>
          <option value="closed">已成交</option>
          <option value="lost">已流失</option>
        </select>
        <button
          onClick={() => fileRef.current?.click()}
          className="flex items-center gap-2 px-4 py-2.5 bg-gray-800 border border-gray-700 rounded-lg text-sm text-gray-300 hover:border-gray-600 transition-colors"
        >
          <Upload className="w-4 h-4" />
          导入CSV
        </button>
        <input ref={fileRef} type="file" accept=".csv" onChange={handleImport} className="hidden" />
        <button
          onClick={openCreate}
          className="flex items-center gap-2 px-4 py-2.5 bg-amber-500 hover:bg-amber-600 text-black font-medium rounded-lg text-sm transition-colors"
        >
          <Plus className="w-4 h-4" />
          新建线索
        </button>
      </div>

      {/* Table */}
      <div className="bg-gray-800 border border-gray-700 rounded-xl overflow-hidden">
        {loading ? (
          <div className="flex items-center justify-center py-12">
            <div className="animate-spin w-6 h-6 border-2 border-amber-500 border-t-transparent rounded-full" />
          </div>
        ) : filtered.length === 0 ? (
          <div className="text-center py-12 text-gray-500 text-sm">
            暂无线索。请添加第一个线索或导入CSV。
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-700">
                  <th className="text-left px-4 py-3 text-gray-400 font-medium">公司</th>
                  <th className="text-left px-4 py-3 text-gray-400 font-medium">联系人</th>
                  <th className="text-left px-4 py-3 text-gray-400 font-medium">邮箱</th>
                  <th className="text-left px-4 py-3 text-gray-400 font-medium hidden md:table-cell">电话</th>
                  <th className="text-left px-4 py-3 text-gray-400 font-medium hidden lg:table-cell">行业</th>
                  <th className="text-left px-4 py-3 text-gray-400 font-medium">评分</th>
                  <th className="text-left px-4 py-3 text-gray-400 font-medium">状态</th>
                  <th className="text-right px-4 py-3 text-gray-400 font-medium">操作</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((lead) => {
                  const id = lead?.id ?? lead?._id;
                  return (
                    <tr key={id} className="border-b border-gray-700/50 hover:bg-gray-700/20">
                      <td className="px-4 py-3">
                        <Link to={`/leads/${id}`} className="text-white font-medium hover:text-amber-400 transition-colors">
                          {lead?.company ?? '—'}
                        </Link>
                      </td>
                      <td className="px-4 py-3 text-gray-300">{lead?.contact_name ?? lead?.contactName ?? '—'}</td>
                      <td className="px-4 py-3 text-gray-300">{lead?.email ?? '—'}</td>
                      <td className="px-4 py-3 text-gray-400 hidden md:table-cell">{lead?.phone ?? '—'}</td>
                      <td className="px-4 py-3 text-gray-400 hidden lg:table-cell">{lead?.industry ?? '—'}</td>
                      <td className="px-4 py-3">
                        <div className="flex items-center gap-2">
                          <div className="flex-1 h-2 bg-gray-700 rounded-full overflow-hidden max-w-[60px]">
                            <div
                              className={`h-full rounded-full ${getScoreColor(lead?.score ?? 0)}`}
                              style={{ width: `${lead?.score ?? 0}%` }}
                            />
                          </div>
                          <span className="text-xs text-gray-400 w-8">{lead?.score ?? 0}</span>
                        </div>
                      </td>
                      <td className="px-4 py-3">
                        <span className={`inline-flex px-2.5 py-0.5 rounded-full text-xs font-medium border ${STATUS_COLORS[lead?.status] ?? STATUS_COLORS.new}`}>
                          {STATUS_LABELS[lead?.status] ?? STATUS_LABELS.new}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-right">
                        <div className="flex items-center justify-end gap-1">
                          <button
                            onClick={() => openEdit(lead)}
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
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60">
          <div className="bg-gray-800 border border-gray-700 rounded-xl w-full max-w-lg mx-4 p-6">
            <div className="flex items-center justify-between mb-5">
              <h3 className="text-lg font-semibold text-white">
                {editingLead ? '编辑线索' : '新建线索'}
              </h3>
              <button onClick={() => { setShowModal(false); setEditingLead(null); }} className="text-gray-400 hover:text-white">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm text-gray-400 mb-1">公司</label>
                  <input
                    type="text"
                    value={form.company}
                    onChange={(e) => setForm({ ...form, company: e.target.value })}
                    className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                    required
                  />
                </div>
                <div>
                  <label className="block text-sm text-gray-400 mb-1">联系人</label>
                  <input
                    type="text"
                    value={form.contact_name}
                    onChange={(e) => setForm({ ...form, contact_name: e.target.value })}
                    className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                    required
                  />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm text-gray-400 mb-1">邮箱</label>
                  <input
                    type="email"
                    value={form.email}
                    onChange={(e) => setForm({ ...form, email: e.target.value })}
                    className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                    required
                  />
                </div>
                <div>
                  <label className="block text-sm text-gray-400 mb-1">电话</label>
                  <input
                    type="text"
                    value={form.phone}
                    onChange={(e) => setForm({ ...form, phone: e.target.value })}
                    className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                  />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm text-gray-400 mb-1">行业</label>
                  <input
                    type="text"
                    value={form.industry}
                    onChange={(e) => setForm({ ...form, industry: e.target.value })}
                    className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                  />
                </div>
                <div>
                  <label className="block text-sm text-gray-400 mb-1">状态</label>
                  <select
                    value={form.status}
                    onChange={(e) => setForm({ ...form, status: e.target.value })}
                    className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                  >
                    <option value="new">新建</option>
                    <option value="contacted">已联系</option>
                    <option value="interested">有意向</option>
                    <option value="meeting_booked">已约会议</option>
                    <option value="closed">已成交</option>
                    <option value="lost">已流失</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="block text-sm text-gray-400 mb-1">评分 (0-100)</label>
                <input
                  type="number"
                  min="0"
                  max="100"
                  value={form.score}
                  onChange={(e) => setForm({ ...form, score: parseInt(e.target.value) || 0 })}
                  className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
                />
              </div>
              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => { setShowModal(false); setEditingLead(null); }}
                  className="px-4 py-2 text-sm text-gray-400 hover:text-white transition-colors"
                >
                  取消
                </button>
                <button
                  type="submit"
                  className="px-6 py-2 bg-amber-500 hover:bg-amber-600 text-black font-medium rounded-lg text-sm transition-colors"
                >
                  {editingLead ? '更新' : '创建'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
