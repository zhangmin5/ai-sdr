import { useState, useEffect } from 'react';
import { Globe, Plus, Eye, Copy, Trash2, BarChart3, Edit3, X } from 'lucide-react';
import { showToast } from '../components/Toast';
import { api } from '../api';

const EMPTY_PAGE = {
  title: '',
  headline: '',
  subheadline: '',
  cta_text: '立即咨询',
  cta_link: '',
  features: [''],
  testimonials: [{ name: '', text: '' }],
  theme_color: '#f59e0b',
  status: 'draft',
};

export default function LandingPages() {
  const [pages, setPages] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState({ ...EMPTY_PAGE });
  const [statsMap, setStatsMap] = useState({});

  useEffect(() => {
    loadPages();
  }, []);

  const loadPages = async () => {
    try {
      setLoading(true);
      const data = await api.landingPages.list();
      setPages(Array.isArray(data) ? data : []);
      data?.forEach?.(async (p) => {
        try {
          const s = await api.landingPages.stats(p?.id);
          setStatsMap((prev) => ({ ...prev, [p?.id]: s }));
        } catch {}
      });
    } catch {
      setPages([]);
    } finally {
      setLoading(false);
    }
  };

  const openCreate = () => {
    setEditing(null);
    setForm({ ...EMPTY_PAGE });
    setShowModal(true);
  };

  const openEdit = (page) => {
    setEditing(page?.id);
    setForm({
      title: page?.title ?? '',
      headline: page?.headline ?? '',
      subheadline: page?.subheadline ?? '',
      cta_text: page?.cta_text ?? '立即咨询',
      cta_link: page?.cta_link ?? '',
      features: page?.features?.length ? page.features : [''],
      testimonials: page?.testimonials?.length ? page.testimonials : [{ name: '', text: '' }],
      theme_color: page?.theme_color ?? '#f59e0b',
      status: page?.status ?? 'draft',
    });
    setShowModal(true);
  };

  const handleSave = async () => {
    try {
      if (editing) {
        await api.landingPages.update(editing, form);
        showToast('落地页已更新', 'success');
      } else {
        await api.landingPages.create(form);
        showToast('落地页已创建', 'success');
      }
      setShowModal(false);
      loadPages();
    } catch {
      showToast('保存失败', 'error');
    }
  };

  const handleDelete = async (id) => {
    if (!confirm('确定删除此落地页？')) return;
    try {
      await api.landingPages.delete(id);
      showToast('已删除', 'success');
      loadPages();
    } catch {
      showToast('删除失败', 'error');
    }
  };

  const handlePublish = async (id) => {
    try {
      await api.landingPages.publish(id);
      showToast('已发布', 'success');
      loadPages();
    } catch {
      showToast('发布失败', 'error');
    }
  };

  const copyUrl = (slug) => {
    const url = `${window.location.origin}/api/landing-pages/public/${slug}`;
    navigator.clipboard?.writeText?.(url);
    showToast('链接已复制', 'success');
  };

  const addFeature = () => setForm((p) => ({ ...p, features: [...p.features, ''] }));
  const removeFeature = (i) => setForm((p) => ({ ...p, features: p.features.filter((_, idx) => idx !== i) }));
  const updateFeature = (i, v) => setForm((p) => ({ ...p, features: p.features.map((f, idx) => idx === i ? v : f) }));

  const addTestimonial = () => setForm((p) => ({ ...p, testimonials: [...p.testimonials, { name: '', text: '' }] }));
  const removeTestimonial = (i) => setForm((p) => ({ ...p, testimonials: p.testimonials.filter((_, idx) => idx !== i) }));
  const updateTestimonial = (i, field, v) => setForm((p) => ({
    ...p,
    testimonials: p.testimonials.map((t, idx) => idx === i ? { ...t, [field]: v } : t),
  }));

  const publicUrl = (slug) => `${window.location.origin}/api/landing-pages/public/${slug}`;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-white">落地页管理</h2>
          <p className="text-sm text-gray-400">创建和管理高转化落地页</p>
        </div>
        <button onClick={openCreate} className="flex items-center gap-2 px-4 py-2 bg-amber-500 hover:bg-amber-600 text-black font-medium rounded-lg text-sm transition-colors">
          <Plus className="w-4 h-4" />
          创建落地页
        </button>
      </div>

      {/* Grid */}
      {loading ? (
        <div className="text-center py-12 text-gray-400">加载中...</div>
      ) : pages?.length === 0 ? (
        <div className="text-center py-16 bg-gray-800/50 rounded-xl border border-gray-700">
          <Globe className="w-12 h-12 mx-auto text-gray-600 mb-3" />
          <p className="text-gray-400">还没有落地页</p>
          <p className="text-gray-500 text-sm">点击上方按钮创建第一个落地页</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {pages?.map?.((page) => {
            const stats = statsMap[page?.id] ?? {};
            return (
              <div key={page?.id} className="bg-gray-800 border border-gray-700 rounded-xl p-5 hover:border-amber-500/30 transition-colors">
                <div className="flex items-start justify-between mb-3">
                  <div className="flex-1 min-w-0">
                    <h3 className="text-white font-semibold truncate">{page?.title}</h3>
                    <p className="text-xs text-gray-500 font-mono">/{page?.slug}</p>
                  </div>
                  <span className={`shrink-0 px-2 py-0.5 rounded text-xs font-medium ${page?.status === 'published' ? 'bg-green-500/10 text-green-400' : 'bg-yellow-500/10 text-yellow-400'}`}>
                    {page?.status === 'published' ? '已发布' : '草稿'}
                  </span>
                </div>

                {/* Stats */}
                <div className="grid grid-cols-2 gap-3 mb-4">
                  <div className="bg-gray-700/30 rounded-lg p-2 text-center">
                    <Eye className="w-4 h-4 mx-auto text-blue-400 mb-1" />
                    <p className="text-lg font-bold text-white">{stats?.view_count ?? page?.view_count ?? 0}</p>
                    <p className="text-xs text-gray-500">浏览量</p>
                  </div>
                  <div className="bg-gray-700/30 rounded-lg p-2 text-center">
                    <BarChart3 className="w-4 h-4 mx-auto text-amber-400 mb-1" />
                    <p className="text-lg font-bold text-white">{stats?.lead_count ?? page?.lead_count ?? 0}</p>
                    <p className="text-xs text-gray-500">线索数</p>
                  </div>
                </div>

                {/* Actions */}
                <div className="flex items-center gap-2">
                  {page?.status === 'published' && (
                    <>
                      <button onClick={() => window.open(publicUrl(page?.slug), '_blank')} className="flex items-center gap-1 px-3 py-1.5 bg-blue-500/10 text-blue-400 rounded text-xs hover:bg-blue-500/20 transition-colors">
                        <Eye className="w-3 h-3" /> 预览
                      </button>
                      <button onClick={() => copyUrl(page?.slug)} className="flex items-center gap-1 px-3 py-1.5 bg-gray-600/30 text-gray-300 rounded text-xs hover:bg-gray-600/50 transition-colors">
                        <Copy className="w-3 h-3" /> 复制链接
                      </button>
                    </>
                  )}
                  {page?.status !== 'published' && (
                    <button onClick={() => handlePublish(page?.id)} className="flex items-center gap-1 px-3 py-1.5 bg-green-500/10 text-green-400 rounded text-xs hover:bg-green-500/20 transition-colors">
                      发布
                    </button>
                  )}
                  <button onClick={() => openEdit(page)} className="flex items-center gap-1 px-3 py-1.5 bg-amber-500/10 text-amber-400 rounded text-xs hover:bg-amber-500/20 transition-colors">
                    <Edit3 className="w-3 h-3" /> 编辑
                  </button>
                  <button onClick={() => handleDelete(page?.id)} className="ml-auto p-1.5 text-red-400 hover:bg-red-500/10 rounded transition-colors">
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60">
          <div className="bg-gray-800 border border-gray-700 rounded-xl w-full max-w-2xl max-h-[85vh] overflow-y-auto p-6 mx-4">
            <div className="flex items-center justify-between mb-5">
              <h3 className="text-lg font-semibold text-white">{editing ? '编辑落地页' : '创建落地页'}</h3>
              <button onClick={() => setShowModal(false)} className="text-gray-400 hover:text-white"><X className="w-5 h-5" /></button>
            </div>

            <div className="space-y-4">
              <div>
                <label className="block text-sm text-gray-400 mb-1">页面标题</label>
                <input value={form?.title ?? ''} onChange={(e) => setForm((p) => ({ ...p, title: e.target.value }))} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500" placeholder="产品名称" />
              </div>
              <div>
                <label className="block text-sm text-gray-400 mb-1">主标题</label>
                <input value={form?.headline ?? ''} onChange={(e) => setForm((p) => ({ ...p, headline: e.target.value }))} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500" placeholder="用一句话说明核心价值" />
              </div>
              <div>
                <label className="block text-sm text-gray-400 mb-1">副标题</label>
                <input value={form?.subheadline ?? ''} onChange={(e) => setForm((p) => ({ ...p, subheadline: e.target.value }))} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500" />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm text-gray-400 mb-1">CTA文字</label>
                  <input value={form?.cta_text ?? ''} onChange={(e) => setForm((p) => ({ ...p, cta_text: e.target.value }))} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500" />
                </div>
                <div>
                  <label className="block text-sm text-gray-400 mb-1">CTA链接</label>
                  <input value={form?.cta_link ?? ''} onChange={(e) => setForm((p) => ({ ...p, cta_link: e.target.value }))} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500" placeholder="https://..." />
                </div>
              </div>

              {/* Features */}
              <div>
                <div className="flex items-center justify-between mb-2">
                  <label className="text-sm text-gray-400">特性列表</label>
                  <button onClick={addFeature} className="text-xs text-amber-400 hover:text-amber-300">+ 添加</button>
                </div>
                <div className="space-y-2">
                  {form?.features?.map?.((f, i) => (
                    <div key={i} className="flex items-center gap-2">
                      <input value={f ?? ''} onChange={(e) => updateFeature(i, e.target.value)} className="flex-1 px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white focus:outline-none focus:border-amber-500" placeholder="特性描述" />
                      {form?.features?.length > 1 && (
                        <button onClick={() => removeFeature(i)} className="text-red-400 hover:text-red-300"><X className="w-4 h-4" /></button>
                      )}
                    </div>
                  ))}
                </div>
              </div>

              {/* Testimonials */}
              <div>
                <div className="flex items-center justify-between mb-2">
                  <label className="text-sm text-gray-400">客户评价</label>
                  <button onClick={addTestimonial} className="text-xs text-amber-400 hover:text-amber-300">+ 添加</button>
                </div>
                <div className="space-y-3">
                  {form?.testimonials?.map?.((t, i) => (
                    <div key={i} className="bg-gray-700/30 rounded-lg p-3 border border-gray-700/50">
                      <div className="flex items-center gap-2 mb-2">
                        <input value={t?.name ?? ''} onChange={(e) => updateTestimonial(i, 'name', e.target.value)} className="flex-1 px-3 py-1.5 bg-gray-700 border border-gray-600 rounded text-sm text-white focus:outline-none focus:border-amber-500" placeholder="客户姓名" />
                        {form?.testimonials?.length > 1 && (
                          <button onClick={() => removeTestimonial(i)} className="text-red-400 hover:text-red-300"><X className="w-4 h-4" /></button>
                        )}
                      </div>
                      <input value={t?.text ?? ''} onChange={(e) => updateTestimonial(i, 'text', e.target.value)} className="w-full px-3 py-1.5 bg-gray-700 border border-gray-600 rounded text-sm text-white focus:outline-none focus:border-amber-500" placeholder="评价内容" />
                    </div>
                  ))}
                </div>
              </div>

              {/* Theme color */}
              <div>
                <label className="block text-sm text-gray-400 mb-1">主题色</label>
                <div className="flex items-center gap-3">
                  <input type="color" value={form?.theme_color ?? '#f59e0b'} onChange={(e) => setForm((p) => ({ ...p, theme_color: e.target.value }))} className="w-10 h-10 rounded cursor-pointer border-0" />
                  <input value={form?.theme_color ?? '#f59e0b'} onChange={(e) => setForm((p) => ({ ...p, theme_color: e.target.value }))} className="px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm text-white font-mono focus:outline-none focus:border-amber-500 w-32" />
                </div>
              </div>
            </div>

            <div className="flex justify-end gap-3 mt-6">
              <button onClick={() => setShowModal(false)} className="px-4 py-2 text-sm text-gray-400 hover:text-white transition-colors">取消</button>
              <button onClick={handleSave} className="px-6 py-2 bg-amber-500 hover:bg-amber-600 text-black font-medium rounded-lg text-sm transition-colors">
                {editing ? '保存更改' : '创建'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
