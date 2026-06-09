import { useState, useEffect } from 'react';
import { UsersRound, Plus, Crown, Shield, User, X, Edit3, Trash2 } from 'lucide-react';
import { showToast } from '../components/Toast';
import { api } from '../api';

const PLAN_LABELS = { free: '免费', pro: '专业', enterprise: '企业' };
const PLAN_COLORS = { free: 'bg-gray-500/10 text-gray-400', pro: 'bg-blue-500/10 text-blue-400', enterprise: 'bg-amber-500/10 text-amber-400' };
const ROLE_LABELS = { owner: '拥有者', admin: '管理员', member: '成员' };
const ROLE_ICONS = { owner: Crown, admin: Shield, member: User };
const ROLE_COLORS = { owner: 'text-amber-400', admin: 'text-blue-400', member: 'text-gray-400' };

export default function Teams() {
  const [teams, setTeams] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showMemberModal, setShowMemberModal] = useState(false);
  const [showEditModal, setShowEditModal] = useState(false);
  const [selectedTeam, setSelectedTeam] = useState(null);
  const [memberForm, setMemberForm] = useState({ email: '', role: 'member' });
  const [editForm, setEditForm] = useState({ name: '', plan: 'free' });
  const [usageMap, setUsageMap] = useState({});

  useEffect(() => {
    loadTeams();
  }, []);

  const loadTeams = async () => {
    try {
      setLoading(true);
      const data = await api.teams.list();
      setTeams(Array.isArray(data) ? data : []);
      data?.forEach?.(async (t) => {
        try {
          const u = await api.teams.usage(t?.id);
          setUsageMap((prev) => ({ ...prev, [t?.id]: u }));
        } catch {}
      });
    } catch {
      setTeams([]);
    } finally {
      setLoading(false);
    }
  };

  const openAddMember = (team) => {
    setSelectedTeam(team);
    setMemberForm({ email: '', role: 'member' });
    setShowMemberModal(true);
  };

  const openEditTeam = (team) => {
    setSelectedTeam(team);
    setEditForm({ name: team?.name ?? '', plan: team?.plan ?? 'free' });
    setShowEditModal(true);
  };

  const handleAddMember = async () => {
    try {
      await api.teams.addMember(selectedTeam?.id, memberForm);
      showToast('成员已添加', 'success');
      setShowMemberModal(false);
      loadTeams();
    } catch {
      showToast('添加成员失败', 'error');
    }
  };

  const handleRemoveMember = async (teamId, memberId) => {
    if (!confirm('确定移除此成员？')) return;
    try {
      await api.teams.removeMember(teamId, memberId);
      showToast('成员已移除', 'success');
      loadTeams();
    } catch {
      showToast('移除失败', 'error');
    }
  };

  const handleEditTeam = async () => {
    try {
      await api.teams.update(selectedTeam?.id, editForm);
      showToast('团队已更新', 'success');
      setShowEditModal(false);
      loadTeams();
    } catch {
      showToast('更新失败', 'error');
    }
  };

  const handleDeleteTeam = async (id) => {
    if (!confirm('确定删除此团队？')) return;
    try {
      await api.teams.delete(id);
      showToast('团队已删除', 'success');
      loadTeams();
    } catch {
      showToast('删除失败', 'error');
    }
  };

  const ProgressBar = ({ value, max, color = 'amber' }) => {
    const pct = max > 0 ? Math.min((value / max) * 100, 100) : 0;
    const colorMap = { amber: 'bg-amber-500', blue: 'bg-blue-500', green: 'bg-green-500' };
    return (
      <div className="w-full bg-gray-700 rounded-full h-2">
        <div className={`h-2 rounded-full ${colorMap[color] ?? 'bg-amber-500'}`} style={{ width: `${pct}%` }} />
      </div>
    );
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-white">团队管理</h2>
          <p className="text-sm text-gray-400">管理团队成员和使用量</p>
        </div>
      </div>

      {loading ? (
        <div className="text-center py-12 text-gray-400">加载中...</div>
      ) : teams?.length === 0 ? (
        <div className="text-center py-16 bg-gray-800/50 rounded-xl border border-gray-700">
          <UsersRound className="w-12 h-12 mx-auto text-gray-600 mb-3" />
          <p className="text-gray-400">还没有团队</p>
        </div>
      ) : (
        <div className="space-y-6">
          {teams?.map?.((team) => {
            const usage = usageMap[team?.id] ?? {};
            const members = team?.members ?? [];
            return (
              <div key={team?.id} className="bg-gray-800 border border-gray-700 rounded-xl p-6">
                {/* Team header */}
                <div className="flex items-start justify-between mb-5">
                  <div className="flex items-center gap-3">
                    <div className="p-2 rounded-lg bg-amber-500/10">
                      <UsersRound className="w-5 h-5 text-amber-400" />
                    </div>
                    <div>
                      <div className="flex items-center gap-2">
                        <h3 className="text-lg font-semibold text-white">{team?.name}</h3>
                        <span className={`px-2 py-0.5 rounded text-xs font-medium ${PLAN_COLORS[team?.plan] ?? PLAN_COLORS.free}`}>
                          {PLAN_LABELS[team?.plan] ?? '免费'}
                        </span>
                      </div>
                      <p className="text-sm text-gray-400">{members?.length} 名成员</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <button onClick={() => openEditTeam(team)} className="flex items-center gap-1 px-3 py-1.5 bg-amber-500/10 text-amber-400 rounded text-xs hover:bg-amber-500/20 transition-colors">
                      <Edit3 className="w-3 h-3" /> 设置
                    </button>
                    <button onClick={() => handleDeleteTeam(team?.id)} className="p-1.5 text-red-400 hover:bg-red-500/10 rounded transition-colors">
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>

                {/* Usage */}
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-5">
                  <div className="bg-gray-700/30 rounded-lg p-3">
                    <div className="flex justify-between text-sm mb-2">
                      <span className="text-gray-400">线索使用</span>
                      <span className="text-white">{usage?.leads_used ?? 0} / {usage?.leads_max ?? 100}</span>
                    </div>
                    <ProgressBar value={usage?.leads_used ?? 0} max={usage?.leads_max ?? 100} color="amber" />
                  </div>
                  <div className="bg-gray-700/30 rounded-lg p-3">
                    <div className="flex justify-between text-sm mb-2">
                      <span className="text-gray-400">成员数量</span>
                      <span className="text-white">{usage?.members_used ?? members?.length} / {usage?.members_max ?? 5}</span>
                    </div>
                    <ProgressBar value={usage?.members_used ?? members?.length} max={usage?.members_max ?? 5} color="blue" />
                  </div>
                </div>

                {/* Members */}
                <div>
                  <div className="flex items-center justify-between mb-3">
                    <h4 className="text-sm font-medium text-gray-300">成员列表</h4>
                    <button onClick={() => openAddMember(team)} className="flex items-center gap-1 text-xs text-amber-400 hover:text-amber-300">
                      <Plus className="w-3 h-3" /> 添加成员
                    </button>
                  </div>
                  <div className="space-y-2">
                    {members?.map?.((m) => {
                      const RoleIcon = ROLE_ICONS[m?.role] ?? User;
                      return (
                        <div key={m?.id ?? m?.email} className="flex items-center justify-between px-4 py-2.5 bg-gray-700/30 rounded-lg border border-gray-700/50">
                          <div className="flex items-center gap-3">
                            <div className="w-8 h-8 rounded-full bg-gray-600 flex items-center justify-center text-xs text-white font-medium">
                              {(m?.name ?? m?.email ?? '?').charAt(0).toUpperCase()}
                            </div>
                            <div>
                              <p className="text-sm text-white">{m?.name ?? m?.email}</p>
                              <p className="text-xs text-gray-500">{m?.email}</p>
                            </div>
                          </div>
                          <div className="flex items-center gap-2">
                            <span className={`flex items-center gap-1 text-xs ${ROLE_COLORS[m?.role] ?? 'text-gray-400'}`}>
                              <RoleIcon className="w-3 h-3" /> {ROLE_LABELS[m?.role] ?? '成员'}
                            </span>
                            {m?.role !== 'owner' && (
                              <button onClick={() => handleRemoveMember(team?.id, m?.id)} className="text-red-400 hover:text-red-300 ml-2">
                                <X className="w-3.5 h-3.5" />
                              </button>
                            )}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Add Member Modal */}
      {showMemberModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60">
          <div className="bg-gray-800 border border-gray-700 rounded-xl w-full max-w-md p-6 mx-4">
            <div className="flex items-center justify-between mb-5">
              <h3 className="text-lg font-semibold text-white">添加成员</h3>
              <button onClick={() => setShowMemberModal(false)} className="text-gray-400 hover:text-white"><X className="w-5 h-5" /></button>
            </div>
            <div className="space-y-4">
              <div>
                <label className="block text-sm text-gray-400 mb-1">邮箱</label>
                <input value={memberForm?.email ?? ''} onChange={(e) => setMemberForm((p) => ({ ...p, email: e.target.value }))} type="email" className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500" placeholder="member@example.com" />
              </div>
              <div>
                <label className="block text-sm text-gray-400 mb-1">角色</label>
                <select value={memberForm?.role ?? 'member'} onChange={(e) => setMemberForm((p) => ({ ...p, role: e.target.value }))} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500">
                  <option value="admin">管理员</option>
                  <option value="member">成员</option>
                </select>
              </div>
            </div>
            <div className="flex justify-end gap-3 mt-6">
              <button onClick={() => setShowMemberModal(false)} className="px-4 py-2 text-sm text-gray-400 hover:text-white">取消</button>
              <button onClick={handleAddMember} className="px-6 py-2 bg-amber-500 hover:bg-amber-600 text-black font-medium rounded-lg text-sm">添加</button>
            </div>
          </div>
        </div>
      )}

      {/* Edit Team Modal */}
      {showEditModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60">
          <div className="bg-gray-800 border border-gray-700 rounded-xl w-full max-w-md p-6 mx-4">
            <div className="flex items-center justify-between mb-5">
              <h3 className="text-lg font-semibold text-white">团队设置</h3>
              <button onClick={() => setShowEditModal(false)} className="text-gray-400 hover:text-white"><X className="w-5 h-5" /></button>
            </div>
            <div className="space-y-4">
              <div>
                <label className="block text-sm text-gray-400 mb-1">团队名称</label>
                <input value={editForm?.name ?? ''} onChange={(e) => setEditForm((p) => ({ ...p, name: e.target.value }))} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500" />
              </div>
              <div>
                <label className="block text-sm text-gray-400 mb-1">套餐</label>
                <select value={editForm?.plan ?? 'free'} onChange={(e) => setEditForm((p) => ({ ...p, plan: e.target.value }))} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500">
                  <option value="free">免费</option>
                  <option value="pro">专业</option>
                  <option value="enterprise">企业</option>
                </select>
              </div>
            </div>
            <div className="flex justify-end gap-3 mt-6">
              <button onClick={() => setShowEditModal(false)} className="px-4 py-2 text-sm text-gray-400 hover:text-white">取消</button>
              <button onClick={handleEditTeam} className="px-6 py-2 bg-amber-500 hover:bg-amber-600 text-black font-medium rounded-lg text-sm">保存</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
