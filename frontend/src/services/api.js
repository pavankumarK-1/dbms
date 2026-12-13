/**
 * BANKCORE Client API Service
 * Centralizes REST interactions with FastAPI backend.
 */
const API_BASE = '/api/v1';

export const api = {
  // Customers
  getCustomers: async (skip = 0, limit = 50) => {
    const page = Math.floor(skip / limit) + 1;
    const res = await fetch(`${API_BASE}/customers/?page=${page}&size=${limit}`);
    if (!res.ok) throw new Error('Failed to fetch customers');
    const data = await res.json();
    return Array.isArray(data) ? data : (data.items || []);
  },

  // Accounts
  getAccountsByCustomer: async (customerId) => {
    const res = await fetch(`${API_BASE}/customers/${customerId}/accounts`);
    if (!res.ok) throw new Error('Failed to fetch customer accounts');
    const data = await res.json();
    return Array.isArray(data) ? data : (data.items || []);
  },

  getAllAccounts: async (limit = 100) => {
    const res = await fetch(`${API_BASE}/accounts/?page=1&size=${limit}`);
    if (!res.ok) throw new Error('Failed to fetch accounts');
    const data = await res.json();
    return Array.isArray(data) ? data : (data.items || []);
  },

  // Transactions
  getAccountTransactions: async (accountId, limit = 50) => {
    const res = await fetch(`${API_BASE}/transactions/?account_id=${accountId}&page=1&size=${limit}`);
    if (!res.ok) throw new Error('Failed to fetch transaction statement');
    const data = await res.json();
    return Array.isArray(data) ? data : (data.items || []);
  },

  deposit: async (accountId, amount, description = 'Cash Deposit') => {
    const res = await fetch(`${API_BASE}/transactions/deposit`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ account_id: accountId, amount, description }),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Deposit failed');
    }
    return res.json();
  },

  withdraw: async (accountId, amount, description = 'Cash Withdrawal') => {
    const res = await fetch(`${API_BASE}/transactions/withdraw`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ account_id: accountId, amount, description }),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Withdrawal failed');
    }
    return res.json();
  },

  transfer: async (data) => {
    const res = await fetch(`${API_BASE}/transactions/transfer`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Transfer failed');
    }
    return res.json();
  },

  // Loans
  applyLoan: async (data) => {
    const res = await fetch(`${API_BASE}/loans/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Loan application failed');
    }
    return res.json();
  },

  // Dashboard & Metrics
  getDashboardMetrics: async () => {
    const res = await fetch(`${API_BASE}/dashboard/metrics`);
    if (!res.ok) throw new Error('Failed to fetch metrics');
    return res.json();
  },

  // Audit Logs
  getAuditLogs: async (limit = 50) => {
    const res = await fetch(`${API_BASE}/audit-logs/?page=1&size=${limit}`);
    if (!res.ok) throw new Error('Failed to fetch audit trail');
    const data = await res.json();
    return Array.isArray(data) ? data : (data.items || []);
  },
};
