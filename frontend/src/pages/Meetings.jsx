import { useState, useEffect } from 'react';
import { Calendar, Clock, MapPin, User, Plus, Trash2, Edit3 } from 'lucide-react';
import { api } from '../api';
import { showToast } from '../components/Toast';

const statusColors = {
  scheduled: 'bg-blue-500/20 text-blue-400 border-blue-500/30',
  completed: 'bg-green-500/20 text-green-400 border-green-500/30',
  cancelled: 'bg-red-500/20 text-red-400 border-red-500/30',
  no_show: 'bg-yellow-500/20 text-yellow-400 border-yellow-500/30',
};

const statusLabels = {
  scheduled: '已安排',
  completed: '已完成',
  cancelled: '已取消',
  no_show: '未出席',
};

export default function Meetings() {
  const [meetings, setMeetings] = useState([]);
  const [leads, setLeads] = useState([]);
  const [showModal, setShowModal] = useState(false);
  const [form, setForm] = useState({
    lead_id: '',
    title: '销售会议',
    scheduled_at: '',
    duration_minutes: 30,
    location: '',
    notes: '',
  });

  const fetchData = async () => {
    try {
      const [meetingsData, leadsData] = await Promise.all([
        api.meetings.list(),
        api.leads.list(),
      ]);
      setMeetings(meetingsData || []);
      setLeads(leadsData || []);
    } catch (e) {
      console.error('获取数据失败:', e);
    }
  };

  useEffect(() => { fetchData(); }, []);

  const handleCreate = async () => {
    try {
      await api.meetings.create({
        ...form,
        lead_id: Number(form.lead_id),
        duration_minutes: Number(form.duration_minutes),
      });
      showToast('会议已创建', 'success');
      setShowModal(false);
      setForm({ lead_id: '', title: '销售会议', scheduled_at: '', duration_minutes: 30, location: '', notes: '' });
      fetchData();
    } catch (e) {
      console.error('创建会议失败:', e);
      showToast('创建会议失败', 'error');
    }
  };

  const handleUpdateStatus = async (id, status) => {
    try {
      await api.meetings.update(id, { status });
      showToast(`会议状态已更新为${statusLabels[status] ?? status}`, 'info');
      fetchData();
    } catch (e) {
      console.error('更新会议状态失败:', e);
      showToast('更新会议状态失败', 'error');
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm('确定删除此会议？')) return;
    try {
      await api.meetings.delete(id);
      showToast('会议已删除', 'success');
      fetchData();
    } catch (e) {
      console.error('删除会议失败:', e);
      showToast('删除会议失败', 'error');
    }
  };

  const getLeadName = (leadId) => {
    const lead = leads?.find((l) => (l?.id ?? l?._id) === leadId);
    if (!lead) return `线索 #${leadId}`;
    return `${lead?.contact_name ?? lead?.contactName ?? ''} - ${lead?.company ?? lead?.company_name ?? ''}`;
  };

  const formatDate = (dateStr) => {
    if (!dateStr) return '-';
    return new Date(dateStr).toLocaleString('zh-CN', {
      year: 'numeric', month: '2-digit', day: '2-digit',
      hour: '2-digit', minute: '2-digit',
    });
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-white">会议管理</h1>
        <button
          onClick={() => setShowModal(true)}
          className="flex items-center gap-2 px-4 py-2 bg-amber-500 hover:bg-amber-600 text-black font-semibold rounded-lg transition"
        >
          <Plus size={18} /> 新建会议
        </button>
      </div>

      {/* Stats - responsive grid */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        {['scheduled', 'completed', 'cancelled', 'no_show'].map((status) => {
          const count = meetings?.filter((m) => m?.status === status)?.length || 0;
          return (
            <div key={status} className="bg-gray-800 rounded-xl p-4 border border-gray-700">
              <p className="text-gray-400 text-sm">{statusLabels[status]}</p>
              <p className="text-2xl font-bold text-white mt-1">{count}</p>
            </div>
          );
        })}
      </div>

      {/* Meeting List */}
      <div className="space-y-3">
        {meetings?.length === 0 && (
          <div className="text-center py-12 text-gray-500">暂无会议</div>
        )}
        {meetings?.map((meeting) => (
          <div key={meeting?.id} className="bg-gray-800 rounded-xl p-5 border border-gray-700 hover:border-gray-600 transition">
            <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
              <div className="flex-1">
                <div className="flex items-center gap-3 mb-2">
                  <h3 className="text-lg font-semibold text-white">{meeting?.title || '销售会议'}</h3>
                  <span className={`px-2.5 py-0.5 rounded-full text-xs border ${statusColors[meeting?.status] || statusColors.scheduled}`}>
                    {statusLabels[meeting?.status] || meeting?.status}
                  </span>
                </div>
                <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-gray-400">
                  <span className="flex items-center gap-1">
                    <User size={14} /> {getLeadName(meeting?.lead_id)}
                  </span>
                  <span className="flex items-center gap-1">
                    <Calendar size={14} /> {formatDate(meeting?.scheduled_at)}
                  </span>
                  <span className="flex items-center gap-1">
                    <Clock size={14} /> {meeting?.duration_minutes || 30}分钟
                  </span>
                  {meeting?.location && (
                    <span className="flex items-center gap-1">
                      <MapPin size={14} /> {meeting?.location}
                    </span>
                  )}
                </div>
                {meeting?.notes && (
                  <p className="text-gray-500 text-sm mt-2">{meeting?.notes}</p>
                )}
              </div>
              <div className="flex items-center gap-2 sm:ml-4">
                {meeting?.status === 'scheduled' && (
                  <>
                    <button
                      onClick={() => handleUpdateStatus(meeting.id, 'completed')}
                      className="px-3 py-1 text-xs bg-green-500/20 text-green-400 rounded hover:bg-green-500/30 transition"
                    >
                      完成
                    </button>
                    <button
                      onClick={() => handleUpdateStatus(meeting.id, 'cancelled')}
                      className="px-3 py-1 text-xs bg-red-500/20 text-red-400 rounded hover:bg-red-500/30 transition"
                    >
                      取消
                    </button>
                  </>
                )}
                <button
                  onClick={() => handleDelete(meeting?.id)}
                  className="p-1.5 text-gray-500 hover:text-red-400 transition"
                >
                  <Trash2 size={16} />
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Create Modal */}
      {showModal && (
        <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50">
          <div className="bg-gray-800 rounded-2xl p-6 w-full max-w-lg border border-gray-700 mx-4">
            <h2 className="text-xl font-bold text-white mb-4">新建会议</h2>
            <div className="space-y-4">
              <div>
                <label className="block text-sm text-gray-400 mb-1">选择客户</label>
                <select
                  value={form.lead_id}
                  onChange={(e) => setForm({ ...form, lead_id: e.target.value })}
                  className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white"
                >
                  <option value="">选择线索...</option>
                  {leads?.map((lead) => (
                    <option key={lead?.id ?? lead?._id} value={lead?.id ?? lead?._id}>
                      {lead?.contact_name ?? lead?.contactName ?? '未知'} - {lead?.company ?? lead?.company_name ?? ''}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-sm text-gray-400 mb-1">会议标题</label>
                <input
                  value={form.title}
                  onChange={(e) => setForm({ ...form, title: e.target.value })}
                  className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white"
                />
              </div>
              <div>
                <label className="block text-sm text-gray-400 mb-1">会议时间</label>
                <input
                  type="datetime-local"
                  value={form.scheduled_at}
                  onChange={(e) => setForm({ ...form, scheduled_at: e.target.value })}
                  className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white"
                />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm text-gray-400 mb-1">时长(分钟)</label>
                  <input
                    type="number"
                    value={form.duration_minutes}
                    onChange={(e) => setForm({ ...form, duration_minutes: e.target.value })}
                    className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white"
                  />
                </div>
                <div>
                  <label className="block text-sm text-gray-400 mb-1">地点</label>
                  <input
                    value={form.location}
                    onChange={(e) => setForm({ ...form, location: e.target.value })}
                    className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white"
                    placeholder="线上/线下"
                  />
                </div>
              </div>
              <div>
                <label className="block text-sm text-gray-400 mb-1">备注</label>
                <textarea
                  value={form.notes}
                  onChange={(e) => setForm({ ...form, notes: e.target.value })}
                  className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white h-20 resize-none"
                />
              </div>
              <div className="flex gap-3 pt-2">
                <button
                  onClick={handleCreate}
                  className="flex-1 py-2 bg-amber-500 hover:bg-amber-600 text-black font-semibold rounded-lg transition"
                >
                  创建会议
                </button>
                <button
                  onClick={() => setShowModal(false)}
                  className="flex-1 py-2 bg-gray-700 hover:bg-gray-600 text-white rounded-lg transition"
                >
                  取消
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
