import React, { useState, useEffect } from 'react';
import CustomerPortal from './components/CustomerPortal';
import TransferEngine from './components/TransferEngine';
import LoanManager from './components/LoanManager';
import AuditAdminPortal from './components/AuditAdminPortal';
import { api } from './services/api';

export default function App() {
  const [activeTab, setActiveTab] = useState('portal');
  const [customers, setCustomers] = useState([]);
  const [selectedCustomer, setSelectedCustomer] = useState(null);
  const [accounts, setAccounts] = useState([]);
  const [transactions, setTransactions] = useState([]);
  const [stats, setStats] = useState(null);
  const [notification, setNotification] = useState(null);

  const notify = (message, type = 'success') => {
    setNotification({ message, type });
    setTimeout(() => setNotification(null), 5000);
  };

  useEffect(() => {
    loadCustomers();
    loadStats();
  }, []);

  const loadCustomers = async () => {
    try {
      const data = await api.getCustomers();
      setCustomers(data);
      if (data.length > 0 && !selectedCustomer) {
        handleSelectCustomer(data[0]);
      }
    } catch (err) {
      console.error(err);
      notify(err.message || 'Failed to load customers — check that PostgreSQL is running', 'error');
    }
  };

  const loadStats = async () => {
    try {
      const data = await api.getDashboardMetrics();
      setStats(data);
    } catch (err) {
      console.error(err);
      notify(err.message || 'Failed to load dashboard metrics', 'error');
    }
  };

  const handleSelectCustomer = async (cust) => {
    setSelectedCustomer(cust);
    try {
      const accts = await api.getAccountsByCustomer(cust.customer_id);
      setAccounts(accts);
      if (accts.length > 0) {
        loadTransactions(accts[0].account_id);
      } else {
        setTransactions([]);
      }
    } catch (err) {
      notify('Failed to load accounts for customer', 'error');
    }
  };

  const loadTransactions = async (accountId) => {
    try {
      const txs = await api.getAccountTransactions(accountId);
      setTransactions(txs);
    } catch (err) {
      console.error(err);
      notify(err.message || 'Failed to load transactions', 'error');
    }
  };

  return (
    <div className="flex flex-col min-h-screen bg-slate-950 text-slate-100">
      {/* Header */}
      <header className="bg-slate-900/80 backdrop-blur border-b border-slate-800 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-indigo-500 to-sky-400 flex items-center justify-center shadow-lg shadow-indigo-500/20 font-bold text-white text-xl">
              B
            </div>
            <div>
              <h1 className="font-extrabold text-lg text-white tracking-tight flex items-center gap-2">
                BANKCORE
                <span className="text-xs px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 font-medium">
                  PostgreSQL 19 Live
                </span>
              </h1>
              <p className="text-xs text-slate-400">Core Banking Management & Transaction Engine</p>
            </div>
          </div>

          <nav className="flex items-center space-x-1 sm:space-x-2">
            {[
              { id: 'portal', label: 'Customer Portal', icon: 'fa-wallet' },
              { id: 'transfer', label: 'Inter-Account Transfer', icon: 'fa-arrow-right-arrow-left' },
              { id: 'loans', label: 'Loans & EMI', icon: 'fa-landmark' },
              { id: 'admin', label: 'Staff & Audit Trail', icon: 'fa-shield-halved' },
            ].map((t) => (
              <button
                key={t.id}
                onClick={() => setActiveTab(t.id)}
                className={`px-3.5 py-2 rounded-lg text-xs sm:text-sm font-medium transition-all flex items-center gap-2 ${
                  activeTab === t.id
                    ? 'bg-indigo-600 text-white shadow-md shadow-indigo-600/30'
                    : 'text-slate-300 hover:text-white hover:bg-slate-800'
                }`}
              >
                <i className={`fa-solid ${t.icon}`}></i>
                <span>{t.label}</span>
              </button>
            ))}
          </nav>
        </div>
      </header>

      {/* Notification Toast */}
      {notification && (
        <div className="fixed top-20 right-6 z-50 animate-bounce">
          <div
            className={`px-4 py-3 rounded-xl shadow-2xl border text-sm font-medium flex items-center gap-3 ${
              notification.type === 'error'
                ? 'bg-rose-950/90 text-rose-200 border-rose-800'
                : 'bg-emerald-950/90 text-emerald-200 border-emerald-800'
            }`}
          >
            <i className={`fa-solid ${notification.type === 'error' ? 'fa-circle-xmark' : 'fa-circle-check'}`}></i>
            <span>{notification.message}</span>
          </div>
        </div>
      )}

      {/* Main Tab View */}
      <main className="flex-1 max-w-7xl mx-auto w-full px-4 sm:px-6 lg:px-8 py-8">
        {activeTab === 'portal' && (
          <CustomerPortal
            customers={customers}
            selectedCustomer={selectedCustomer}
            onSelectCustomer={handleSelectCustomer}
            accounts={accounts}
            transactions={transactions}
            onRefreshTransactions={loadTransactions}
            notify={notify}
            onDataChanged={() => {
              if (selectedCustomer) handleSelectCustomer(selectedCustomer);
              loadStats();
            }}
          />
        )}

        {activeTab === 'transfer' && (
          <TransferEngine
            accounts={accounts}
            notify={notify}
            onSuccess={() => {
              if (selectedCustomer) handleSelectCustomer(selectedCustomer);
              loadStats();
            }}
          />
        )}

        {activeTab === 'loans' && (
          <LoanManager
            customers={customers}
            accounts={accounts}
            notify={notify}
            onSuccess={() => {
              if (selectedCustomer) handleSelectCustomer(selectedCustomer);
              loadStats();
            }}
          />
        )}

        {activeTab === 'admin' && <AuditAdminPortal stats={stats} notify={notify} />}
      </main>

      <footer className="bg-slate-900 border-t border-slate-800 py-4 text-center text-xs text-slate-500">
        BANKCORE Architecture — Fast, ACID-Compliant, PostgreSQL 19, SQLAlchemy 2.x & React
      </footer>
    </div>
  );
}
