const API_BASE = 'http://localhost:8000/api';

// Global auth token header
let authToken = null;

export function setAuthToken(token) {
  authToken = token;
}

export function clearAuthToken() {
  authToken = null;
}

async function request(url, options = {}) {
  try {
    const headers = {
      'Content-Type': 'application/json',
      ...options?.headers,
    };
    if (authToken) {
      headers['Authorization'] = `Bearer ${authToken}`;
    }
    const res = await fetch(url, {
      ...options,
      headers,
    });
    if (!res.ok) {
      const errorText = await res.text().catch(() => '');
      let errorMsg = `API Error: ${res.status} ${res.statusText}`;
      try {
        const errorJson = JSON.parse(errorText);
        errorMsg = errorJson?.detail ?? errorJson?.message ?? errorMsg;
      } catch { /* use default */ }
      throw new Error(errorMsg);
    }
    const text = await res.text();
    return text ? JSON.parse(text) : {};
  } catch (err) {
    console.error('API request failed:', err);
    throw err;
  }
}

export const api = {
  auth: {
    register: (data) => request(`${API_BASE}/auth/register`, { method: 'POST', body: JSON.stringify(data) }),
    login: (data) => request(`${API_BASE}/auth/login`, { method: 'POST', body: JSON.stringify(data) }),
    getMe: () => request(`${API_BASE}/auth/me`),
    updateMe: (data) => request(`${API_BASE}/auth/me`, { method: 'PUT', body: JSON.stringify(data) }),
    changePassword: (data) => request(`${API_BASE}/auth/change-password`, { method: 'PUT', body: JSON.stringify(data) }),
    createApiKey: (name) => request(`${API_BASE}/auth/api-keys`, { method: 'POST', body: JSON.stringify({ name }) }),
    listApiKeys: () => request(`${API_BASE}/auth/api-keys`),
    deleteApiKey: (id) => request(`${API_BASE}/auth/api-keys/${id}`, { method: 'DELETE' }),
  },
  leads: {
    list: () => request(`${API_BASE}/leads`),
    get: (id) => request(`${API_BASE}/leads/${id}`),
    create: (data) => request(`${API_BASE}/leads`, { method: 'POST', body: JSON.stringify(data) }),
    update: (id, data) => request(`${API_BASE}/leads/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
    delete: (id) => request(`${API_BASE}/leads/${id}`, { method: 'DELETE' }),
    import: (formData) => fetch(`${API_BASE}/leads/import`, { method: 'POST', body: formData }).then(r => r.json()),
    enrich: (id) => request(`${API_BASE}/leads/${id}/enrich`, { method: 'POST' }),
    batchEnrich: (ids) => request(`${API_BASE}/leads/batch-enrich`, { method: 'POST', body: JSON.stringify({ ids }) }),
    score: (id) => request(`${API_BASE}/leads/${id}/score`, { method: 'POST' }),
    timeline: (id) => request(`${API_BASE}/leads/${id}/timeline`),
  },
  campaigns: {
    list: () => request(`${API_BASE}/campaigns`),
    get: (id) => request(`${API_BASE}/campaigns/${id}`),
    create: (data) => request(`${API_BASE}/campaigns`, { method: 'POST', body: JSON.stringify(data) }),
    update: (id, data) => request(`${API_BASE}/campaigns/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
    delete: (id) => request(`${API_BASE}/campaigns/${id}`, { method: 'DELETE' }),
  },
  outreach: {
    logs: () => request(`${API_BASE}/outreach/logs`),
    send: (data) => request(`${API_BASE}/outreach/send`, { method: 'POST', body: JSON.stringify(data) }),
    generateMessage: (data) => request(`${API_BASE}/outreach/generate-message`, { method: 'POST', body: JSON.stringify(data) }),
    batchSend: (data) => request(`${API_BASE}/outreach/batch-send`, { method: 'POST', body: JSON.stringify(data) }),
    stats: (campaignId) => request(`${API_BASE}/outreach/stats/${campaignId}`),
    sendEmail: (data) => request(`${API_BASE}/outreach/send-email`, { method: 'POST', body: JSON.stringify(data) }),
    checkDeliverability: (content) => request(`${API_BASE}/outreach/check-deliverability`, { method: 'POST', body: JSON.stringify({ content }) }),
  },
  followups: {
    sequences: () => request(`${API_BASE}/followups/sequences`),
    pending: () => request(`${API_BASE}/followups/pending`),
    createSequence: (data) => request(`${API_BASE}/followups/sequences`, { method: 'POST', body: JSON.stringify(data) }),
  },
  meetings: {
    list: () => request(`${API_BASE}/meetings`),
    get: (id) => request(`${API_BASE}/meetings/${id}`),
    create: (data) => request(`${API_BASE}/meetings`, { method: 'POST', body: JSON.stringify(data) }),
    update: (id, data) => request(`${API_BASE}/meetings/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
    delete: (id) => request(`${API_BASE}/meetings/${id}`, { method: 'DELETE' }),
  },
  analytics: {
    dashboard: () => request(`${API_BASE}/analytics/dashboard`),
    funnel: () => request(`${API_BASE}/analytics/funnel`),
    events: () => request(`${API_BASE}/analytics/events`),
  },
  abTests: {
    list: () => request(`${API_BASE}/ab-tests`),
    get: (id) => request(`${API_BASE}/ab-tests/${id}`),
    create: (data) => request(`${API_BASE}/ab-tests`, { method: 'POST', body: JSON.stringify(data) }),
    update: (id, data) => request(`${API_BASE}/ab-tests/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
    delete: (id) => request(`${API_BASE}/ab-tests/${id}`, { method: 'DELETE' }),
    start: (id) => request(`${API_BASE}/ab-tests/${id}/start`, { method: 'POST' }),
    recordMetric: (id, data) => request(`${API_BASE}/ab-tests/${id}/metric`, { method: 'POST', body: JSON.stringify(data) }),
    results: (id) => request(`${API_BASE}/ab-tests/${id}/results`),
    selectWinner: (id, variantId) => request(`${API_BASE}/ab-tests/${id}/winner`, { method: 'POST', body: JSON.stringify({ variant_id: variantId }) }),
  },
  templates: {
    list: () => request(`${API_BASE}/templates`),
    get: (id) => request(`${API_BASE}/templates/${id}`),
    create: (data) => request(`${API_BASE}/templates`, { method: 'POST', body: JSON.stringify(data) }),
    update: (id, data) => request(`${API_BASE}/templates/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
    delete: (id) => request(`${API_BASE}/templates/${id}`, { method: 'DELETE' }),
    render: (id, data) => request(`${API_BASE}/templates/${id}/render`, { method: 'POST', body: JSON.stringify(data) }),
  },
  automations: {
    list: () => request(`${API_BASE}/automations`),
    get: (id) => request(`${API_BASE}/automations/${id}`),
    create: (data) => request(`${API_BASE}/automations`, { method: 'POST', body: JSON.stringify(data) }),
    update: (id, data) => request(`${API_BASE}/automations/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
    delete: (id) => request(`${API_BASE}/automations/${id}`, { method: 'DELETE' }),
    toggle: (id) => request(`${API_BASE}/automations/${id}/toggle`, { method: 'POST' }),
    test: (id, data) => request(`${API_BASE}/automations/${id}/test`, { method: 'POST', body: JSON.stringify(data) }),
  },
  landingPages: {
    list: () => request(`${API_BASE}/landing-pages`),
    get: (id) => request(`${API_BASE}/landing-pages/${id}`),
    create: (data) => request(`${API_BASE}/landing-pages`, { method: 'POST', body: JSON.stringify(data) }),
    update: (id, data) => request(`${API_BASE}/landing-pages/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
    delete: (id) => request(`${API_BASE}/landing-pages/${id}`, { method: 'DELETE' }),
    publish: (id) => request(`${API_BASE}/landing-pages/${id}/publish`, { method: 'POST' }),
    stats: (id) => request(`${API_BASE}/landing-pages/${id}/stats`),
  },
  teams: {
    list: () => request(`${API_BASE}/teams`),
    get: (id) => request(`${API_BASE}/teams/${id}`),
    create: (data) => request(`${API_BASE}/teams`, { method: 'POST', body: JSON.stringify(data) }),
    update: (id, data) => request(`${API_BASE}/teams/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
    delete: (id) => request(`${API_BASE}/teams/${id}`, { method: 'DELETE' }),
    addMember: (teamId, data) => request(`${API_BASE}/teams/${teamId}/members`, { method: 'POST', body: JSON.stringify(data) }),
    removeMember: (teamId, memberId) => request(`${API_BASE}/teams/${teamId}/members/${memberId}`, { method: 'DELETE' }),
    updateMember: (teamId, memberId, data) => request(`${API_BASE}/teams/${teamId}/members/${memberId}`, { method: 'PUT', body: JSON.stringify(data) }),
    usage: (teamId) => request(`${API_BASE}/teams/${teamId}/usage`),
  },
  webhooks: {
    list: () => request(`${API_BASE}/webhooks`),
    get: (id) => request(`${API_BASE}/webhooks/${id}`),
    create: (data) => request(`${API_BASE}/webhooks`, { method: 'POST', body: JSON.stringify(data) }),
    update: (id, data) => request(`${API_BASE}/webhooks/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
    delete: (id) => request(`${API_BASE}/webhooks/${id}`, { method: 'DELETE' }),
    test: (id) => request(`${API_BASE}/webhooks/${id}/test`, { method: 'POST' }),
  },
  channels: {
    list: () => request(`${API_BASE}/channels`),
    send: (data) => request(`${API_BASE}/channels/send`, { method: 'POST', body: JSON.stringify(data) }),
    feishu: {
      status: () => request(`${API_BASE}/channels/feishu/status`),
      send: (data) => request(`${API_BASE}/channels/feishu/send`, { method: 'POST', body: JSON.stringify(data) }),
    },
    wecom: {
      status: () => request(`${API_BASE}/channels/wecom/status`),
      send: (data) => request(`${API_BASE}/channels/wecom/send`, { method: 'POST', body: JSON.stringify(data) }),
    },
  },
};
