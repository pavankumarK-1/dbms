import React, { useState } from 'react';
import { api } from '../services/api';

export default function CustomerPortal({
  customers,
  selectedCustomer,
  onSelectCustomer,
  accounts,
  transactions,
  onRefreshTransactions,
  notify,
  onDataChanged,
}) {
  const [depositModalOpen, setDepositModalOpen] = useState(false);
  const [depositTarget, setDepositTarget] = useState(null);
  const [depositAmount, setDepositAmount] = useState('');
  const [depositType, setDepositType] = useState('DEPOSIT');
  const [submitting, setSubmitting] = useState(false);

  const handleDepositSubmit = async (e) => {
    e.preventDefault();
    if (!depositAmount || parseFloat(depositAmount) <= 0) {
      notify('Please enter a valid positive amount', 'error');
      return;
    }
    setSubmitting(true);
    try {
      if (depositType === 'DEPOSIT') {
        await api.deposit(depositTarget.account_id, parseFloat(depositAmount));
      } else {
        await api.withdraw(depositTarget.account_id, parseFloat(depositAmount));
      }
      notify(`${depositType} of ₹${depositAmount} completed successfully!`);
      setDepositModalOpen(false);
      setDepositAmount('');
      onDataChanged();
    } catch (err) {
      notify(err.message, 'error');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Customer Selector */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-lg">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">
              Select Active Customer
            </label>
            <div className="flex items-center gap-3">
              <select
                value={selectedCustomer ? selectedCustomer.customer_id : ''}
                onChange={(e) => {
                  const found = customers.find((c) => String(c.customer_id) === String(e.target.value));
                  if (found) onSelectCustomer(found);
                }}
                className="bg-slate-800 border border-slate-700 text-white rounded-xl px-4 py-2.5 text-sm focus:ring-2 focus:ring-indigo-500 outline-none w-full sm:w-80"
              >
                {customers.length === 0 ? (
                  <option value="">No customers found</option>
                ) : (
                  customers.map((c) => (
                    <option key={c.customer_id} value={c.customer_id}>
                      {c.full_name} ({c.email})
                    </option>
                  ))
                )}
              </select>
              {selectedCustomer && (
                <span
                  className={`px-2.5 py-1 rounded-full text-xs font-semibold uppercase tracking-wider ${
                    selectedCustomer.kyc_status === 'VERIFIED'
                      ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                      : 'bg-amber-500/10 text-amber-400 border border-amber-500/20'
                  }`}
                >
                  KYC: {selectedCustomer.kyc_status}
                </span>
              )}
            </div>
          </div>

          {selectedCustomer && (
            <div className="text-xs text-slate-400 space-y-1">
              <div><span className="text-slate-500">Address:</span> {selectedCustomer.street_address}, {selectedCustomer.postal_code}</div>
              <div><span className="text-slate-500">Phone:</span> {selectedCustomer.phone}</div>
              <div><span className="text-slate-500">Date of Birth:</span> {selectedCustomer.date_of_birth}</div>
            </div>
          )}
        </div>
      </div>

      {/* Account Cards */}
      <div>
        <h2 className="text-base font-semibold text-slate-300 mb-3 flex items-center gap-2">
          <i className="fa-solid fa-credit-card text-indigo-400"></i>
          Active Accounts & Financial Positions
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {accounts.map((acct) => (
            <div
              key={acct.account_id}
              className="bg-gradient-to-br from-slate-900 to-slate-800/80 border border-slate-800 rounded-2xl p-5 hover:border-slate-700 transition shadow-lg relative overflow-hidden group"
            >
              <div className="flex justify-between items-start mb-3">
                <div>
                  <span className="text-xs font-semibold px-2 py-0.5 rounded bg-slate-800 text-slate-300 uppercase tracking-wider">
                    {acct.account_type}
                  </span>
                  <div className="mono text-xs text-slate-400 mt-1.5">{acct.account_number}</div>
                </div>
                <span className="text-xs font-semibold px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                  {acct.status}
                </span>
              </div>

              <div className="my-4">
                <div className="text-xs text-slate-400">Available Balance</div>
                <div className="text-2xl font-black text-white tracking-tight flex items-baseline gap-1 mt-0.5">
                  <span className="text-sm font-semibold text-indigo-400">₹</span>
                  <span>
                    {parseFloat(acct.balance).toLocaleString('en-IN', {
                      minimumFractionDigits: 2,
                      maximumFractionDigits: 2,
                    })}
                  </span>
                </div>
              </div>

              <div className="flex gap-2 pt-2 border-t border-slate-800/80">
                <button
                  onClick={() => {
                    setDepositTarget(acct);
                    setDepositType('DEPOSIT');
                    setDepositModalOpen(true);
                  }}
                  className="flex-1 py-1.5 rounded-lg bg-emerald-600/20 hover:bg-emerald-600/30 text-emerald-300 border border-emerald-600/30 text-xs font-medium transition"
                >
                  + Deposit
                </button>
                <button
                  onClick={() => {
                    setDepositTarget(acct);
                    setDepositType('WITHDRAWAL');
                    setDepositModalOpen(true);
                  }}
                  className="flex-1 py-1.5 rounded-lg bg-rose-600/20 hover:bg-rose-600/30 text-rose-300 border border-rose-600/30 text-xs font-medium transition"
                >
                  - Withdraw
                </button>
                <button
                  onClick={() => onRefreshTransactions(acct.account_id)}
                  className="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs transition"
                  title="View Ledger Statement"
                >
                  <i className="fa-solid fa-clock-rotate-left"></i>
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Transactions Table */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-lg">
        <h3 className="font-bold text-slate-200 text-sm mb-3 flex items-center gap-2">
          <i className="fa-solid fa-list-check text-sky-400"></i>
          Real-Time Double-Entry Audit Ledger
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-800 text-slate-400 uppercase tracking-wider font-semibold">
                <th className="py-3 px-3">Timestamp</th>
                <th className="py-3 px-3">Reference No</th>
                <th className="py-3 px-3">Type</th>
                <th className="py-3 px-3">Description</th>
                <th className="py-3 px-3 text-right">Amount (₹)</th>
                <th className="py-3 px-3 text-right">Balance After (₹)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60 font-medium">
              {transactions.length === 0 ? (
                <tr>
                  <td colSpan="6" className="text-center py-8 text-slate-500">
                    No transactions recorded for this account.
                  </td>
                </tr>
              ) : (
                transactions.map((tx) => {
                  const isCredit = tx.transaction_type === 'DEPOSIT' || tx.transaction_type === 'TRANSFER_CREDIT';
                  return (
                    <tr key={tx.transaction_id} className="hover:bg-slate-800/40 transition">
                      <td className="py-3 px-3 text-slate-400 mono">
                        {new Date(tx.transaction_date).toLocaleString()}
                      </td>
                      <td className="py-3 px-3 text-slate-300 mono">{tx.reference_number || '—'}</td>
                      <td className="py-3 px-3">
                        <span
                          className={`px-2 py-0.5 rounded text-[10px] font-bold tracking-wider uppercase ${
                            isCredit
                              ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                              : 'bg-rose-500/10 text-rose-400 border border-rose-500/20'
                          }`}
                        >
                          {tx.transaction_type}
                        </span>
                      </td>
                      <td className="py-3 px-3 text-slate-300">{tx.description}</td>
                      <td className={`py-3 px-3 text-right font-bold mono ${isCredit ? 'text-emerald-400' : 'text-rose-400'}`}>
                        {isCredit ? '+' : '-'}₹{parseFloat(tx.amount).toFixed(2)}
                      </td>
                      <td className="py-3 px-3 text-right text-slate-200 mono">
                        ₹{parseFloat(tx.balance_after).toFixed(2)}
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Modal */}
      {depositModalOpen && (
        <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl max-w-md w-full p-6 shadow-2xl">
            <div className="flex justify-between items-center mb-4">
              <h3 className="font-bold text-white text-base">Execute {depositType}</h3>
              <button onClick={() => setDepositModalOpen(false)} className="text-slate-400 hover:text-white">
                <i className="fa-solid fa-xmark"></i>
              </button>
            </div>
            <form onSubmit={handleDepositSubmit} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-400 mb-1">Target Account</label>
                <div className="bg-slate-800 px-3 py-2 rounded-xl text-xs text-slate-200 mono">
                  {depositTarget ? `${depositTarget.account_number} (${depositTarget.account_type})` : ''}
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-400 mb-1">Amount (₹)</label>
                <input
                  type="number"
                  step="0.01"
                  min="1"
                  required
                  placeholder="e.g. 500.00"
                  value={depositAmount}
                  onChange={(e) => setDepositAmount(e.target.value)}
                  className="w-full bg-slate-800 border border-slate-700 text-white rounded-xl px-4 py-2.5 text-sm focus:ring-2 focus:ring-indigo-500 outline-none"
                />
              </div>
              <div className="flex gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setDepositModalOpen(false)}
                  className="flex-1 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="flex-1 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold shadow-lg shadow-indigo-600/30"
                >
                  {submitting ? 'Processing...' : `Confirm ${depositType}`}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
