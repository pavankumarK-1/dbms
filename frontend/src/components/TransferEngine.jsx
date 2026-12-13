import React, { useState, useEffect } from 'react';
import { api } from '../services/api';

export default function TransferEngine({ accounts, notify, onSuccess }) {
  const [allAccounts, setAllAccounts] = useState([]);
  const [srcAccount, setSrcAccount] = useState('');
  const [destAccount, setDestAccount] = useState('');
  const [amount, setAmount] = useState('');
  const [idempotencyKey, setIdempotencyKey] = useState('');
  const [description, setDescription] = useState('Interbank Transfer');
  const [submitting, setSubmitting] = useState(false);

  const generateKey = () => {
    const uuid = ([1e7] + -1e3 + -4e3 + -8e3 + -1e11).replace(/[018]/g, (c) =>
      (c ^ (crypto.getRandomValues(new Uint8Array(1))[0] & (15 >> (c / 4)))).toString(16)
    );
    setIdempotencyKey(`TRF-CLI-${uuid.substring(0, 16)}`);
  };

  useEffect(() => {
    generateKey();
    loadAllAccounts();
  }, []);

  const loadAllAccounts = async () => {
    try {
      const data = await api.getAllAccounts(100);
      setAllAccounts(data);
      if (data.length >= 2) {
        setSrcAccount(data[0].account_id);
        setDestAccount(data[1].account_id);
      }
    } catch (err) {
      console.error(err);
    }
  };

  const handleTransfer = async (e) => {
    e.preventDefault();
    if (srcAccount === destAccount) {
      notify('Source and Destination accounts cannot be the same', 'error');
      return;
    }
    if (!amount || parseFloat(amount) <= 0) {
      notify('Please enter a valid transfer amount', 'error');
      return;
    }

    setSubmitting(true);
    try {
      const result = await api.transfer({
        source_account_id: srcAccount,
        destination_account_id: destAccount,
        amount: parseFloat(amount),
        idempotency_key: idempotencyKey,
        description,
      });

      notify(`Transfer of ₹${amount} completed successfully!`);
      setAmount('');
      generateKey();
      loadAllAccounts();
      onSuccess();
    } catch (err) {
      notify(err.message, 'error');
    } finally {
      setSubmitting(false);
    }
  };

  const srcAcctObj = allAccounts.find((a) => a.account_id === srcAccount);
  const dstAcctObj = allAccounts.find((a) => a.account_id === destAccount);

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl">
        <div className="flex items-center gap-3 mb-6">
          <div className="w-10 h-10 rounded-xl bg-indigo-500/10 border border-indigo-500/20 text-indigo-400 flex items-center justify-center">
            <i className="fa-solid fa-arrow-right-arrow-left text-lg"></i>
          </div>
          <div>
            <h2 className="text-base font-bold text-white">ACID Atomic Transfer Engine</h2>
            <p className="text-xs text-slate-400">
              Pessimistic Row Locking, Deadlock-Free Deterministic Ordering & Idempotency
            </p>
          </div>
        </div>

        <form onSubmit={handleTransfer} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-400 mb-1">Source Account (Debit)</label>
              <select
                value={srcAccount}
                onChange={(e) => setSrcAccount(e.target.value)}
                className="w-full bg-slate-800 border border-slate-700 text-white rounded-xl px-3 py-2 text-xs focus:ring-2 focus:ring-indigo-500 outline-none"
              >
                {allAccounts.map((a) => (
                  <option key={a.account_id} value={a.account_id}>
                    {a.account_number} ({a.account_type} - ₹{parseFloat(a.balance).toFixed(2)})
                  </option>
                ))}
              </select>
              {srcAcctObj && (
                <div className="mt-1 text-[11px] text-slate-500">
                  Balance: <span className="text-emerald-400 font-semibold">₹{parseFloat(srcAcctObj.balance).toFixed(2)}</span>
                </div>
              )}
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-400 mb-1">Destination Account (Credit)</label>
              <select
                value={destAccount}
                onChange={(e) => setDestAccount(e.target.value)}
                className="w-full bg-slate-800 border border-slate-700 text-white rounded-xl px-3 py-2 text-xs focus:ring-2 focus:ring-indigo-500 outline-none"
              >
                {allAccounts.map((a) => (
                  <option key={a.account_id} value={a.account_id}>
                    {a.account_number} ({a.account_type} - ₹{parseFloat(a.balance).toFixed(2)})
                  </option>
                ))}
              </select>
              {dstAcctObj && (
                <div className="mt-1 text-[11px] text-slate-500">
                  Balance: <span className="text-sky-400 font-semibold">₹{parseFloat(dstAcctObj.balance).toFixed(2)}</span>
                </div>
              )}
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-400 mb-1">Transfer Amount (₹)</label>
            <input
              type="number"
              step="0.01"
              min="1"
              required
              placeholder="0.00"
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
              className="w-full bg-slate-800 border border-slate-700 text-white rounded-xl px-4 py-2.5 text-sm focus:ring-2 focus:ring-indigo-500 outline-none"
            />
          </div>

          <div>
            <div className="flex justify-between items-center mb-1">
              <label className="block text-xs font-semibold text-slate-400">Idempotency Key</label>
              <button
                type="button"
                onClick={generateKey}
                className="text-[11px] text-indigo-400 hover:text-indigo-300 font-medium"
              >
                <i className="fa-solid fa-arrows-rotate mr-1"></i>Regenerate
              </button>
            </div>
            <input
              type="text"
              required
              value={idempotencyKey}
              onChange={(e) => setIdempotencyKey(e.target.value)}
              className="w-full bg-slate-800 border border-slate-700 text-slate-300 rounded-xl px-4 py-2 text-xs mono focus:ring-2 focus:ring-indigo-500 outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-400 mb-1">Transfer Description / Memo</label>
            <input
              type="text"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="w-full bg-slate-800 border border-slate-700 text-white rounded-xl px-4 py-2 text-xs focus:ring-2 focus:ring-indigo-500 outline-none"
            />
          </div>

          <div className="pt-3">
            <button
              type="submit"
              disabled={submitting}
              className="w-full py-3 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-bold shadow-lg shadow-indigo-600/30 transition flex items-center justify-center gap-2"
            >
              {submitting ? 'Locking Rows & Executing...' : 'Execute Atomic Transfer'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
