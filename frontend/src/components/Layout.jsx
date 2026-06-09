import { useState, useEffect, useRef } from 'react';
import { Outlet, NavLink, useLocation, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  Users,
  Megaphone,
  Send,
  Calendar,
  Settings,
  Flame,
  Menu,
  X,
  Activity,
  FlaskConical,
  FileText,
  Zap,
  Globe,
  UsersRound,
  Link2,
  ChevronDown,
  User,
  Key,
  LogOut,
} from 'lucide-react';
import ToastContainer from './Toast';
import { useAuth } from '../contexts/AuthContext';

const PAGE_TITLES = {
  '/': '概览',
  '/leads': '线索管理',
  '/campaigns': '营销活动',
  '/outreach': '触达',
  '/meetings': '会议管理',
  '/ab-tests': 'A/B测试',
  '/templates': '模板',
  '/automations': '自动化',
  '/landing-pages': '落地页',
  '/teams': '团队',
  '/webhooks': 'Webhook',
  '/settings': '设置',
};

const navItems = [
  { to: '/', icon: LayoutDashboard, label: '概览' },
  { to: '/leads', icon: Users, label: '线索' },
  { to: '/campaigns', icon: Megaphone, label: '营销活动' },
  { to: '/outreach', icon: Send, label: '触达' },
  { to: '/meetings', icon: Calendar, label: '会议' },
  { to: '/ab-tests', icon: FlaskConical, label: 'A/B测试' },
  { to: '/templates', icon: FileText, label: '模板' },
  { to: '/automations', icon: Zap, label: '自动化' },
  { to: '/landing-pages', icon: Globe, label: '落地页' },
  { to: '/teams', icon: UsersRound, label: '团队' },
  { to: '/webhooks', icon: Link2, label: 'Webhook' },
  { to: '/settings', icon: Settings, label: '设置' },
];

export default function Layout() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [userMenuOpen, setUserMenuOpen] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const menuRef = useRef(null);

  const getPageTitle = () => {
    if (PAGE_TITLES[location.pathname]) return PAGE_TITLES[location.pathname];
    if (location.pathname.startsWith('/leads/')) return '线索详情';
    return '概览';
  };

  // Close dropdown on click outside
  useEffect(() => {
    function handleClickOutside(e) {
      if (menuRef.current && !menuRef.current.contains(e.target)) {
        setUserMenuOpen(false);
      }
    }
    if (userMenuOpen) {
      document.addEventListener('mousedown', handleClickOutside);
      return () => document.removeEventListener('mousedown', handleClickOutside);
    }
  }, [userMenuOpen]);

  const handleLogout = () => {
    setUserMenuOpen(false);
    logout();
    navigate('/login', { replace: true });
  };

  const userName = user?.full_name ?? user?.name ?? user?.email ?? '用户';
  const userInitial = (userName?.[0] ?? 'U').toUpperCase();

  return (
    <div className="flex h-screen bg-gray-900 text-gray-100">
      <ToastContainer />

      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/50 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 transform bg-gray-800 border-r border-gray-700 transition-transform duration-200 ease-in-out lg:relative lg:translate-x-0 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex items-center gap-3 px-6 py-5 border-b border-gray-700">
          <Flame className="w-8 h-8 text-amber-500" />
          <div>
            <h1 className="text-xl font-bold text-white">SalesForge AI</h1>
            <p className="text-xs text-gray-400">AI智能SDR助手</p>
          </div>
          <button
            className="ml-auto lg:hidden text-gray-400 hover:text-white"
            onClick={() => setSidebarOpen(false)}
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="mt-6 px-3 overflow-y-auto" style={{ maxHeight: 'calc(100vh - 140px)' }}>
          {navItems.map(({ to, icon: Icon, label }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 px-4 py-3 rounded-lg mb-1 text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-amber-500/10 text-amber-400 border border-amber-500/20'
                    : 'text-gray-300 hover:bg-gray-700/50 hover:text-white'
                }`
              }
            >
              <Icon className="w-5 h-5" />
              {label}
            </NavLink>
          ))}
        </nav>

        <div className="absolute bottom-0 left-0 right-0 p-4 border-t border-gray-700">
          <div className="flex items-center gap-2 px-3 py-2 rounded-lg bg-gray-700/50">
            <Activity className="w-4 h-4 text-green-400" />
            <span className="text-xs text-gray-300">系统在线</span>
            <span className="ml-auto w-2 h-2 rounded-full bg-green-400 animate-pulse" />
          </div>
        </div>
      </aside>

      {/* Main content */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Top bar */}
        <header className="flex items-center gap-4 px-6 py-4 bg-gray-800/50 border-b border-gray-700 backdrop-blur-sm">
          <button
            className="lg:hidden text-gray-400 hover:text-white"
            onClick={() => setSidebarOpen(true)}
          >
            <Menu className="w-6 h-6" />
          </button>
          <div className="flex-1">
            <h2 className="text-lg font-semibold text-white">
              {getPageTitle()}
            </h2>
          </div>

          {/* User Menu */}
          <div className="relative" ref={menuRef}>
            <button
              onClick={() => setUserMenuOpen((prev) => !prev)}
              className="flex items-center gap-2 px-3 py-1.5 rounded-lg hover:bg-gray-700/50 transition-colors"
            >
              <div className="w-7 h-7 rounded-full bg-amber-500/20 flex items-center justify-center">
                <span className="text-xs font-bold text-amber-400">{userInitial}</span>
              </div>
              <span className="text-sm text-gray-300 hidden sm:inline max-w-[120px] truncate">{userName}</span>
              <ChevronDown className={`w-4 h-4 text-gray-400 transition-transform ${userMenuOpen ? 'rotate-180' : ''}`} />
            </button>

            {userMenuOpen && (
              <div className="absolute right-0 top-full mt-2 w-48 bg-gray-800 border border-gray-700 rounded-lg shadow-xl py-1 z-50">
                <button
                  onClick={() => { setUserMenuOpen(false); navigate('/settings'); }}
                  className="flex items-center gap-3 w-full px-4 py-2.5 text-sm text-gray-300 hover:bg-gray-700/50 hover:text-white transition-colors"
                >
                  <User className="w-4 h-4" />
                  个人设置
                </button>
                <button
                  onClick={() => { setUserMenuOpen(false); navigate('/settings?tab=apikeys'); }}
                  className="flex items-center gap-3 w-full px-4 py-2.5 text-sm text-gray-300 hover:bg-gray-700/50 hover:text-white transition-colors"
                >
                  <Key className="w-4 h-4" />
                  API密钥
                </button>
                <div className="border-t border-gray-700 my-1" />
                <button
                  onClick={handleLogout}
                  className="flex items-center gap-3 w-full px-4 py-2.5 text-sm text-red-400 hover:bg-red-500/10 transition-colors"
                >
                  <LogOut className="w-4 h-4" />
                  退出登录
                </button>
              </div>
            )}
          </div>
        </header>

        {/* Page content */}
        <main className="flex-1 overflow-auto p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
