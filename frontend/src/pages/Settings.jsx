import { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Save, Bot, Clock, Bell, CheckCircle2, Globe, Link2, UsersRound, Mail, MessageSquare, Wifi, Flame, User, Lock, Key, Plus, Trash2, Eye, EyeOff } from 'lucide-react';
import { showToast } from '../components/Toast';
import { api } from '../api';
import { useAuth } from '../contexts/AuthContext';

const STORAGE_KEY = 'salesforge_settings';

const DEFAULT_SETTINGS = {
  llm: {
    provider: 'openai',
    model: 'gpt-4',
    api_key: '',
    base_url: 'https://api.openai.com/v1',
  },
  followup: {
    step1_delay: 2,
    step2_delay: 5,
    step3_delay: 10,
    step4_delay: 21,
    max_steps: 4,
  },
  notifications: {
    email_notifications: true,
    meeting_reminders: true,
    lead_alerts: true,
    daily_summary: false,
  },
};

const PROVIDERS = [
  { value: 'openai', label: 'OpenAI' },
  { value: 'anthropic', label: 'Anthropic' },
  { value: 'deepseek', label: 'DeepSeek' },
  { value: 'zhipu', label: '智谱AI' },
  { value: 'qwen', label: '通义千问' },
  { value: 'custom', label: '自定义' },
];

const MODELS = {
  openai: ['gpt-4', 'gpt-4o', 'gpt-4o-mini', 'gpt-3.5-turbo'],
  anthropic: ['claude-3-opus', 'claude-3-sonnet', 'claude-3-haiku'],
  deepseek: ['deepseek-chat', 'deepseek-coder'],
  zhipu: ['glm-4', 'glm-4-flash', 'glm-3-turbo'],
  qwen: ['qwen-max', 'qwen-plus', 'qwen-turbo'],
  custom: ['custom-model'],
};

export default function Settings() {
  const [searchParams] = useSearchParams();
  const { user } = useAuth();
  const [settings, setSettings] = useState(DEFAULT_SETTINGS);
  const [saved, setSaved] = useState(false);
  const [channels, setChannels] = useState({
    feishu: { app_id: '', app_secret: '', status: 'unknown' },
    wecom: { corp_id: '', corp_secret: '', agent_id: '', status: 'unknown' },
  });
  const [channelTesting, setChannelTesting] = useState({});
  const [warmup, setWarmup] = useState({ enabled: true, current_day: 1, daily_limit: 5, progress: 20 });

  // Profile state
  const [profileForm, setProfileForm] = useState({
    full_name: user?.full_name ?? user?.name ?? '',
    email: user?.email ?? '',
  });
  const [profileSaving, setProfileSaving] = useState(false);

  // Password state
  const [passwordForm, setPasswordForm] = useState({ current_password: '', new_password: '', confirm_password: '' });
  const [passwordSaving, setPasswordSaving] = useState(false);
  const [showPasswords, setShowPasswords] = useState({});

  // API keys state
  const [apiKeys, setApiKeys] = useState([]);
  const [apiKeysLoading, setApiKeysLoading] = useState(false);
  const [newKeyName, setNewKeyName] = useState('');
  const [creatingKey, setCreatingKey] = useState(false);
  const [newKeySecret, setNewKeySecret] = useState(null);

  useEffect(() => {
    try {
      const stored = localStorage.getItem(STORAGE_KEY);
      if (stored) {
        const parsed = JSON.parse(stored);
        setSettings({
          llm: { ...DEFAULT_SETTINGS.llm, ...parsed?.llm },
          followup: { ...DEFAULT_SETTINGS.followup, ...parsed?.followup },
          notifications: { ...DEFAULT_SETTINGS.notifications, ...parsed?.notifications },
        });
      }
    } catch (e) {
      console.error('加载设置失败:', e);
    }

    // Load API keys
    loadApiKeys();
  }, []);

  // Update profile form when user changes
  useEffect(() => {
    if (user) {
      setProfileForm({
        full_name: user?.full_name ?? user?.name ?? '',
        email: user?.email ?? '',
      });
    }
  }, [user]);

  // Scroll to API keys tab if requested
  useEffect(() => {
    if (searchParams.get('tab') === 'apikeys') {
      const el = document.getElementById('api-keys-section');
      if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  }, [searchParams]);

  const loadApiKeys = async () => {
    setApiKeysLoading(true);
    try {
      const data = await api.auth.listApiKeys();
      setApiKeys(Array.isArray(data) ? data : data?.keys ?? []);
    } catch {
      // API keys may not be available yet
      setApiKeys([]);
    } finally {
      setApiKeysLoading(false);
    }
  };

  const handleSave = () => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(settings));
      setSaved(true);
      showToast('设置已保存', 'success');
      setTimeout(() => setSaved(false), 2000);
    } catch (e) {
      console.error('保存设置失败:', e);
      showToast('保存设置失败', 'error');
    }
  };

  const updateLLM = (key, value) => {
    setSettings((prev) => ({
      ...prev,
      llm: { ...prev.llm, [key]: value },
    }));
  };

  const updateFollowup = (key, value) => {
    setSettings((prev) => ({
      ...prev,
      followup: { ...prev.followup, [key]: Number(value) },
    }));
  };

  const updateNotification = (key) => {
    setSettings((prev) => ({
      ...prev,
      notifications: { ...prev.notifications, [key]: !prev.notifications[key] },
    }));
  };

  const handleProfileSave = async () => {
    setProfileSaving(true);
    try {
      await api.auth.updateMe({ full_name: profileForm?.full_name });
      showToast('个人资料已更新', 'success');
    } catch (err) {
      showToast(err?.message ?? '更新失败', 'error');
    } finally {
      setProfileSaving(false);
    }
  };

  const handlePasswordChange = async () => {
    if (passwordForm?.new_password !== passwordForm?.confirm_password) {
      showToast('两次输入的新密码不一致', 'error');
      return;
    }
    if ((passwordForm?.new_password?.length ?? 0) < 6) {
      showToast('新密码长度至少6个字符', 'error');
      return;
    }
    setPasswordSaving(true);
    try {
      await api.auth.changePassword({
        current_password: passwordForm?.current_password,
        new_password: passwordForm?.new_password,
      });
      showToast('密码已修改', 'success');
      setPasswordForm({ current_password: '', new_password: '', confirm_password: '' });
    } catch (err) {
      showToast(err?.message ?? '修改密码失败', 'error');
    } finally {
      setPasswordSaving(false);
    }
  };

  const handleCreateApiKey = async () => {
    if (!newKeyName?.trim()) {
      showToast('请输入密钥名称', 'error');
      return;
    }
    setCreatingKey(true);
    try {
      const data = await api.auth.createApiKey(newKeyName.trim());
      setNewKeySecret(data?.key ?? data?.api_key ?? '');
      setNewKeyName('');
      showToast('API密钥已创建', 'success');
      loadApiKeys();
    } catch (err) {
      showToast(err?.message ?? '创建密钥失败', 'error');
    } finally {
      setCreatingKey(false);
    }
  };

  const handleDeleteApiKey = async (id) => {
    try {
      await api.auth.deleteApiKey(id);
      showToast('API密钥已删除', 'success');
      loadApiKeys();
    } catch (err) {
      showToast(err?.message ?? '删除密钥失败', 'error');
    }
  };

  const availableModels = MODELS[settings?.llm?.provider] ?? MODELS.custom;

  return (
    <div className="max-w-3xl space-y-6">
      {/* Profile Section */}
      <div className="bg-gray-800 border border-gray-700 rounded-xl p-6">
        <div className="flex items-center gap-3 mb-5">
          <div className="p-2 rounded-lg bg-amber-500/10">
            <User className="w-5 h-5 text-amber-400" />
          </div>
          <div>
            <h3 className="text-lg font-semibold text-white">个人资料</h3>
            <p className="text-sm text-gray-400">管理您的个人信息</p>
          </div>
        </div>

        <div className="flex items-center gap-4 mb-5">
          <div className="w-16 h-16 rounded-full bg-amber-500/20 flex items-center justify-center shrink-0">
            <span className="text-2xl font-bold text-amber-400">
              {(profileForm?.full_name?.[0] ?? profileForm?.email?.[0] ?? 'U').toUpperCase()}
            </span>
          </div>
          <div>
            <p className="text-white font-medium">{profileForm?.full_name || '未设置姓名'}</p>
            <p className="text-sm text-gray-400">{profileForm?.email || '未设置邮箱'}</p>
          </div>
        </div>

        <div className="space-y-4">
          <div>
            <label className="block text-sm text-gray-400 mb-1">姓名</label>
            <input
              type="text"
              value={profileForm?.full_name ?? ''}
              onChange={(e) => setProfileForm((p) => ({ ...p, full_name: e.target.value }))}
              placeholder="您的姓名"
              className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white placeholder-gray-500 focus:outline-none focus:border-amber-500"
            />
          </div>
          <div>
            <label className="block text-sm text-gray-400 mb-1">邮箱</label>
            <input
              type="email"
              value={profileForm?.email ?? ''}
              readOnly
              className="w-full px-3 py-2 bg-gray-700/50 border border-gray-600/50 rounded-lg text-sm text-gray-400 cursor-not-allowed"
            />
            <p className="text-xs text-gray-500 mt-1">邮箱不可修改</p>
          </div>
          <div className="flex justify-end">
            <button
              onClick={handleProfileSave}
              disabled={profileSaving}
              className="flex items-center gap-2 px-4 py-2 bg-amber-500 hover:bg-amber-600 disabled:bg-amber-500/50 text-black font-medium rounded-lg text-sm transition-colors"
            >
              {profileSaving ? (
                <><div className="w-4 h-4 border-2 border-black border-t-transparent rounded-full animate-spin" /> 保存中...</>
              ) : (
                <><Save className="w-4 h-4" /> 保存资料</>
              )}
            </button>
          </div>
        </div>
      </div>

      {/* Change Password Section */}
      <div className="bg-gray-800 border border-gray-700 rounded-xl p-6">
        <div className="flex items-center gap-3 mb-5">
          <div className="p-2 rounded-lg bg-red-500/10">
            <Lock className="w-5 h-5 text-red-400" />
          </div>
          <div>
            <h3 className="text-lg font-semibold text-white">修改密码</h3>
            <p className="text-sm text-gray-400">更改您的登录密码</p>
          </div>
        </div>

        <div className="space-y-4">
          <div>
            <label className="block text-sm text-gray-400 mb-1">当前密码</label>
            <div className="relative">
              <input
                type={showPasswords?.current ? 'text' : 'password'}
                value={passwordForm?.current_password ?? ''}
                onChange={(e) => setPasswordForm((p) => ({ ...p, current_password: e.target.value }))}
                placeholder="输入当前密码"
                className="w-full px-3 py-2 pr-10 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white placeholder-gray-500 focus:outline-none focus:border-amber-500"
              />
              <button
                type="button"
                onClick={() => setShowPasswords((p) => ({ ...p, current: !p.current }))}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-white"
              >
                {showPasswords?.current ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
          </div>
          <div>
            <label className="block text-sm text-gray-400 mb-1">新密码</label>
            <div className="relative">
              <input
                type={showPasswords?.new_pass ? 'text' : 'password'}
                value={passwordForm?.new_password ?? ''}
                onChange={(e) => setPasswordForm((p) => ({ ...p, new_password: e.target.value }))}
                placeholder="输入新密码（至少6位）"
                className="w-full px-3 py-2 pr-10 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white placeholder-gray-500 focus:outline-none focus:border-amber-500"
              />
              <button
                type="button"
                onClick={() => setShowPasswords((p) => ({ ...p, new_pass: !p.new_pass }))}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-white"
              >
                {showPasswords?.new_pass ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
          </div>
          <div>
            <label className="block text-sm text-gray-400 mb-1">确认新密码</label>
            <div className="relative">
              <input
                type={showPasswords?.confirm ? 'text' : 'password'}
                value={passwordForm?.confirm_password ?? ''}
                onChange={(e) => setPasswordForm((p) => ({ ...p, confirm_password: e.target.value }))}
                placeholder="再次输入新密码"
                className="w-full px-3 py-2 pr-10 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white placeholder-gray-500 focus:outline-none focus:border-amber-500"
              />
              <button
                type="button"
                onClick={() => setShowPasswords((p) => ({ ...p, confirm: !p.confirm }))}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-white"
              >
                {showPasswords?.confirm ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
          </div>
          <div className="flex justify-end">
            <button
              onClick={handlePasswordChange}
              disabled={passwordSaving}
              className="flex items-center gap-2 px-4 py-2 bg-red-500/10 text-red-400 hover:bg-red-500/20 disabled:opacity-50 font-medium rounded-lg text-sm transition-colors border border-red-500/20"
            >
              {passwordSaving ? (
                <><div className="w-4 h-4 border-2 border-red-400 border-t-transparent rounded-full animate-spin" /> 修改中...</>
              ) : (
                <><Lock className="w-4 h-4" /> 修改密码</>
              )}
            </button>
          </div>
        </div>
      </div>

      {/* API Keys Section */}
      <div id="api-keys-section" className="bg-gray-800 border border-gray-700 rounded-xl p-6">
        <div className="flex items-center gap-3 mb-5">
          <div className="p-2 rounded-lg bg-indigo-500/10">
            <Key className="w-5 h-5 text-indigo-400" />
          </div>
          <div>
            <h3 className="text-lg font-semibold text-white">API密钥</h3>
            <p className="text-sm text-gray-400">管理您的API访问密钥</p>
          </div>
        </div>

        {/* New key secret display */}
        {newKeySecret && (
          <div className="mb-4 px-4 py-3 rounded-lg bg-green-500/10 border border-green-500/30">
            <p className="text-sm text-green-400 font-medium mb-1">新密钥已创建！请立即复制，此密钥不会再次显示：</p>
            <div className="flex items-center gap-2">
              <code className="flex-1 px-3 py-2 bg-gray-900 rounded text-xs text-green-300 font-mono break-all select-all">
                {newKeySecret}
              </code>
              <button
                onClick={() => { navigator.clipboard?.writeText(newKeySecret); showToast('已复制到剪贴板', 'success'); }}
                className="px-3 py-2 bg-green-500/10 text-green-400 rounded text-xs hover:bg-green-500/20 transition-colors shrink-0"
              >
                复制
              </button>
              <button
                onClick={() => setNewKeySecret(null)}
                className="px-3 py-2 bg-gray-700 text-gray-400 rounded text-xs hover:text-white transition-colors shrink-0"
              >
                关闭
              </button>
            </div>
          </div>
        )}

        {/* Create new key */}
        <div className="flex items-center gap-3 mb-4">
          <input
            type="text"
            value={newKeyName ?? ''}
            onChange={(e) => setNewKeyName(e.target.value)}
            placeholder="输入密钥名称"
            className="flex-1 px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white placeholder-gray-500 focus:outline-none focus:border-amber-500"
            onKeyDown={(e) => { if (e.key === 'Enter') handleCreateApiKey(); }}
          />
          <button
            onClick={handleCreateApiKey}
            disabled={creatingKey}
            className="flex items-center gap-2 px-4 py-2 bg-indigo-500/10 text-indigo-400 rounded-lg text-sm hover:bg-indigo-500/20 transition-colors border border-indigo-500/20 disabled:opacity-50"
          >
            {creatingKey ? (
              <div className="w-4 h-4 border-2 border-indigo-400 border-t-transparent rounded-full animate-spin" />
            ) : (
              <Plus className="w-4 h-4" />
            )}
            创建
          </button>
        </div>

        {/* Keys list */}
        {apiKeysLoading ? (
          <div className="flex items-center justify-center py-8">
            <div className="w-6 h-6 border-2 border-indigo-400 border-t-transparent rounded-full animate-spin" />
          </div>
        ) : apiKeys?.length > 0 ? (
          <div className="space-y-2">
            {apiKeys.map((key) => (
              <div key={key?.id ?? key?.name} className="flex items-center justify-between px-4 py-3 bg-gray-700/30 rounded-lg border border-gray-700/50">
                <div className="flex items-center gap-3">
                  <Key className="w-4 h-4 text-gray-500" />
                  <div>
                    <p className="text-sm text-white font-medium">{key?.name ?? '未命名'}</p>
                    <p className="text-xs text-gray-500 font-mono">{key?.prefix ?? key?.key_prefix ?? 'sk-***'}</p>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <span className="text-xs text-gray-500">{key?.created_at ? new Date(key.created_at).toLocaleDateString('zh-CN') : ''}</span>
                  <button
                    onClick={() => handleDeleteApiKey(key?.id)}
                    className="p-1.5 text-gray-500 hover:text-red-400 hover:bg-red-500/10 rounded transition-colors"
                    title="删除密钥"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center py-8 text-gray-500 text-sm">
            暂无API密钥，请创建新密钥
          </div>
        )}
      </div>

      {/* LLM Configuration */}
      <div className="bg-gray-800 border border-gray-700 rounded-xl p-6">
        <div className="flex items-center gap-3 mb-5">
          <div className="p-2 rounded-lg bg-amber-500/10">
            <Bot className="w-5 h-5 text-amber-400" />
          </div>
          <div>
            <h3 className="text-lg font-semibold text-white">LLM配置</h3>
            <p className="text-sm text-gray-400">配置AI模型提供商和参数</p>
          </div>
        </div>

        <div className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm text-gray-400 mb-1">模型提供商</label>
              <select
                value={settings?.llm?.provider ?? 'openai'}
                onChange={(e) => {
                  const provider = e.target.value;
                  const models = MODELS[provider] ?? ['custom-model'];
                  updateLLM('provider', provider);
                  updateLLM('model', models[0]);
                }}
                className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
              >
                {PROVIDERS.map((p) => (
                  <option key={p.value} value={p.value}>{p.label}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm text-gray-400 mb-1">模型</label>
              <select
                value={settings?.llm?.model ?? 'gpt-4'}
                onChange={(e) => updateLLM('model', e.target.value)}
                className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
              >
                {availableModels.map((m) => (
                  <option key={m} value={m}>{m}</option>
                ))}
              </select>
            </div>
          </div>
          <div>
            <label className="block text-sm text-gray-400 mb-1">API Key</label>
            <input
              type="password"
              value={settings?.llm?.api_key ?? ''}
              onChange={(e) => updateLLM('api_key', e.target.value)}
              placeholder="sk-..."
              className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white placeholder-gray-500 focus:outline-none focus:border-amber-500"
            />
          </div>
          <div>
            <label className="block text-sm text-gray-400 mb-1">Base URL</label>
            <input
              type="text"
              value={settings?.llm?.base_url ?? ''}
              onChange={(e) => updateLLM('base_url', e.target.value)}
              className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
            />
          </div>
        </div>
      </div>

      {/* Follow-up Strategy */}
      <div className="bg-gray-800 border border-gray-700 rounded-xl p-6">
        <div className="flex items-center gap-3 mb-5">
          <div className="p-2 rounded-lg bg-blue-500/10">
            <Clock className="w-5 h-5 text-blue-400" />
          </div>
          <div>
            <h3 className="text-lg font-semibold text-white">跟进策略</h3>
            <p className="text-sm text-gray-400">设置每步跟进的延迟天数</p>
          </div>
        </div>

        <div className="space-y-4">
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            <div>
              <label className="block text-sm text-gray-400 mb-1">第一步(天)</label>
              <input
                type="number"
                min="1"
                value={settings?.followup?.step1_delay ?? 2}
                onChange={(e) => updateFollowup('step1_delay', e.target.value)}
                className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
              />
            </div>
            <div>
              <label className="block text-sm text-gray-400 mb-1">第二步(天)</label>
              <input
                type="number"
                min="1"
                value={settings?.followup?.step2_delay ?? 5}
                onChange={(e) => updateFollowup('step2_delay', e.target.value)}
                className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
              />
            </div>
            <div>
              <label className="block text-sm text-gray-400 mb-1">第三步(天)</label>
              <input
                type="number"
                min="1"
                value={settings?.followup?.step3_delay ?? 10}
                onChange={(e) => updateFollowup('step3_delay', e.target.value)}
                className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
              />
            </div>
            <div>
              <label className="block text-sm text-gray-400 mb-1">第四步(天)</label>
              <input
                type="number"
                min="1"
                value={settings?.followup?.step4_delay ?? 21}
                onChange={(e) => updateFollowup('step4_delay', e.target.value)}
                className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
              />
            </div>
          </div>
          <div>
            <label className="block text-sm text-gray-400 mb-1">最大跟进步骤数</label>
            <input
              type="number"
              min="1"
              max="10"
              value={settings?.followup?.max_steps ?? 4}
              onChange={(e) => updateFollowup('max_steps', e.target.value)}
              className="w-full max-w-[200px] px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500"
            />
          </div>
        </div>
      </div>

      {/* Notification Settings */}
      <div className="bg-gray-800 border border-gray-700 rounded-xl p-6">
        <div className="flex items-center gap-3 mb-5">
          <div className="p-2 rounded-lg bg-green-500/10">
            <Bell className="w-5 h-5 text-green-400" />
          </div>
          <div>
            <h3 className="text-lg font-semibold text-white">通知设置</h3>
            <p className="text-sm text-gray-400">管理系统通知偏好</p>
          </div>
        </div>

        <div className="space-y-3">
          {[
            { key: 'email_notifications', label: '邮件通知', desc: '接收触达活动的邮件通知' },
            { key: 'meeting_reminders', label: '会议提醒', desc: '在会议开始前收到提醒' },
            { key: 'lead_alerts', label: '线索提醒', desc: '新线索和高分线索变化提醒' },
            { key: 'daily_summary', label: '每日摘要', desc: '每天接收工作摘要报告' },
          ].map(({ key, label, desc }) => (
            <div
              key={key}
              className="flex items-center justify-between px-4 py-3 bg-gray-700/30 rounded-lg border border-gray-700/50"
            >
              <div>
                <p className="text-sm text-white font-medium">{label}</p>
                <p className="text-xs text-gray-500">{desc}</p>
              </div>
              <button
                onClick={() => updateNotification(key)}
                className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                  settings?.notifications?.[key] ? 'bg-amber-500' : 'bg-gray-600'
                }`}
              >
                <span
                  className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                    settings?.notifications?.[key] ? 'translate-x-6' : 'translate-x-1'
                  }`}
                />
              </button>
            </div>
          ))}
        </div>
      </div>

      {/* Channel Configuration */}
      <div className="bg-gray-800 border border-gray-700 rounded-xl p-6">
        <div className="flex items-center gap-3 mb-5">
          <div className="p-2 rounded-lg bg-purple-500/10">
            <Globe className="w-5 h-5 text-purple-400" />
          </div>
          <div>
            <h3 className="text-lg font-semibold text-white">渠道配置</h3>
            <p className="text-sm text-gray-400">配置消息触达渠道</p>
          </div>
        </div>

        <div className="space-y-4">
          {/* Feishu */}
          <div className="bg-gray-700/30 rounded-lg p-4 border border-gray-700/50">
            <div className="flex items-center gap-2 mb-3">
              <MessageSquare className="w-4 h-4 text-blue-400" />
              <h4 className="text-sm font-medium text-white">飞书 (Feishu)</h4>
              <span className={`ml-auto flex items-center gap-1 text-xs ${channels?.feishu?.status === 'connected' ? 'text-green-400' : channels?.feishu?.status === 'error' ? 'text-red-400' : 'text-gray-500'}`}>
                <Wifi className="w-3 h-3" />
                {channels?.feishu?.status === 'connected' ? '已连接' : channels?.feishu?.status === 'error' ? '连接失败' : '未配置'}
              </span>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs text-gray-400 mb-1">App ID</label>
                <input value={channels?.feishu?.app_id ?? ''} onChange={(e) => setChannels((p) => ({ ...p, feishu: { ...p.feishu, app_id: e.target.value } }))} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500" placeholder="cli_xxx" />
              </div>
              <div>
                <label className="block text-xs text-gray-400 mb-1">App Secret</label>
                <input type="password" value={channels?.feishu?.app_secret ?? ''} onChange={(e) => setChannels((p) => ({ ...p, feishu: { ...p.feishu, app_secret: e.target.value } }))} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500" />
              </div>
            </div>
            <button onClick={async () => {
              setChannelTesting((p) => ({ ...p, feishu: true }));
              try {
                await api.channels.feishu.status();
                setChannels((p) => ({ ...p, feishu: { ...p.feishu, status: 'connected' } }));
                showToast('飞书连接成功', 'success');
              } catch {
                setChannels((p) => ({ ...p, feishu: { ...p.feishu, status: 'error' } }));
                showToast('飞书连接失败', 'error');
              } finally {
                setChannelTesting((p) => ({ ...p, feishu: false }));
              }
            }} disabled={channelTesting?.feishu} className="mt-3 px-4 py-1.5 bg-blue-500/10 text-blue-400 rounded text-xs hover:bg-blue-500/20 transition-colors disabled:opacity-50">
              {channelTesting?.feishu ? '测试中...' : '测试连接'}
            </button>
          </div>

          {/* WeCom */}
          <div className="bg-gray-700/30 rounded-lg p-4 border border-gray-700/50">
            <div className="flex items-center gap-2 mb-3">
              <UsersRound className="w-4 h-4 text-green-400" />
              <h4 className="text-sm font-medium text-white">企业微信 (WeCom)</h4>
              <span className={`ml-auto flex items-center gap-1 text-xs ${channels?.wecom?.status === 'connected' ? 'text-green-400' : channels?.wecom?.status === 'error' ? 'text-red-400' : 'text-gray-500'}`}>
                <Wifi className="w-3 h-3" />
                {channels?.wecom?.status === 'connected' ? '已连接' : channels?.wecom?.status === 'error' ? '连接失败' : '未配置'}
              </span>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div>
                <label className="block text-xs text-gray-400 mb-1">Corp ID</label>
                <input value={channels?.wecom?.corp_id ?? ''} onChange={(e) => setChannels((p) => ({ ...p, wecom: { ...p.wecom, corp_id: e.target.value } }))} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500" />
              </div>
              <div>
                <label className="block text-xs text-gray-400 mb-1">Corp Secret</label>
                <input type="password" value={channels?.wecom?.corp_secret ?? ''} onChange={(e) => setChannels((p) => ({ ...p, wecom: { ...p.wecom, corp_secret: e.target.value } }))} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500" />
              </div>
              <div>
                <label className="block text-xs text-gray-400 mb-1">Agent ID</label>
                <input value={channels?.wecom?.agent_id ?? ''} onChange={(e) => setChannels((p) => ({ ...p, wecom: { ...p.wecom, agent_id: e.target.value } }))} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500" />
              </div>
            </div>
            <button onClick={async () => {
              setChannelTesting((p) => ({ ...p, wecom: true }));
              try {
                await api.channels.wecom.status();
                setChannels((p) => ({ ...p, wecom: { ...p.wecom, status: 'connected' } }));
                showToast('企业微信连接成功', 'success');
              } catch {
                setChannels((p) => ({ ...p, wecom: { ...p.wecom, status: 'error' } }));
                showToast('企业微信连接失败', 'error');
              } finally {
                setChannelTesting((p) => ({ ...p, wecom: false }));
              }
            }} disabled={channelTesting?.wecom} className="mt-3 px-4 py-1.5 bg-green-500/10 text-green-400 rounded text-xs hover:bg-green-500/20 transition-colors disabled:opacity-50">
              {channelTesting?.wecom ? '测试中...' : '测试连接'}
            </button>
          </div>

          {/* Email note */}
          <div className="bg-gray-700/30 rounded-lg p-4 border border-gray-700/50">
            <div className="flex items-center gap-2">
              <Mail className="w-4 h-4 text-amber-400" />
              <h4 className="text-sm font-medium text-white">邮件 (Email)</h4>
              <span className="ml-auto text-xs text-gray-500">已在 LLM 配置中管理</span>
            </div>
            <p className="text-xs text-gray-400 mt-1">SMTP 邮件渠道配置通过后端环境变量管理，无需在此页面配置。</p>
          </div>
        </div>
      </div>

      {/* Warmup Progress */}
      <div className="bg-gray-800 border border-gray-700 rounded-xl p-6">
        <div className="flex items-center gap-3 mb-5">
          <div className="p-2 rounded-lg bg-orange-500/10">
            <Flame className="w-5 h-5 text-orange-400" />
          </div>
          <div>
            <h3 className="text-lg font-semibold text-white">Warmup 进度</h3>
            <p className="text-sm text-gray-400">邮件预热发送进度</p>
          </div>
        </div>
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <span className="text-sm text-gray-400">当前进度</span>
            <span className="text-sm text-white font-medium">第 {warmup?.current_day ?? 1} 天 / 30 天</span>
          </div>
          <div className="w-full bg-gray-700 rounded-full h-3">
            <div className="h-3 rounded-full bg-gradient-to-r from-amber-500 to-orange-500 transition-all" style={{ width: `${warmup?.progress ?? 20}%` }} />
          </div>
          <div className="flex items-center justify-between text-xs text-gray-500">
            <span>今日限额: {warmup?.daily_limit ?? 5} 封</span>
            <span>{warmup?.enabled ? '预热进行中' : '预热已暂停'}</span>
          </div>
          <div className="flex items-center gap-3">
            <button
              onClick={() => setWarmup((p) => ({ ...p, enabled: !p.enabled }))}
              className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${warmup?.enabled ? 'bg-amber-500' : 'bg-gray-600'}`}
            >
              <span className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${warmup?.enabled ? 'translate-x-6' : 'translate-x-1'}`} />
            </button>
            <span className="text-sm text-gray-400">{warmup?.enabled ? '启用预热' : '预热已暂停'}</span>
          </div>
        </div>
      </div>

      {/* Save Button */}
      <div className="flex justify-end">
        <button
          onClick={handleSave}
          className={`flex items-center gap-2 px-6 py-2.5 font-medium rounded-lg text-sm transition-colors ${
            saved
              ? 'bg-green-500 text-white'
              : 'bg-amber-500 hover:bg-amber-600 text-black'
          }`}
        >
          {saved ? (
            <>
              <CheckCircle2 className="w-4 h-4" />
              已保存
            </>
          ) : (
            <>
              <Save className="w-4 h-4" />
              保存设置
            </>
          )}
        </button>
      </div>
    </div>
  );
}
