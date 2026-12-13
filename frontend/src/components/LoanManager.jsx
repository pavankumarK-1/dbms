import React, { useState, useMemo, useEffect } from 'react';
import { api } from '../services/api';

export default function LoanManager({ customers, accounts, notify, onSuccess }) {
  const [borrowerId, setBorrowerId] = useState('');
  const [borrowerAccounts, setBorrowerAccounts] = useState([]);
  const [disburseAccountId, setDisburseAccountId] = useState('');
  const [loanType, setLoanType] = useState('PERSONAL');
  const [principal, setPrincipal] = useState(100000);
  const [interestRate, setInterestRate] = useState(10.5);
  const [termMonths, setTermMonths] = useState(24);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (customers.length > 0 && !borrowerId) {
      setBorrowerId(customers[0].customer_id);
    }
  }, [customers, borrowerId]);

  useEffect(() => {
    if (!borrowerId) {
      setBorrowerAccounts(accounts);
      setDisburseAccountId(accounts.length > 0 ? accounts[0].account_id : '');
      return;
    }
    let cancelled = false;
    api.getAccountsByCustomer(borrowerId)
      .then((accts) => {
        if (cancelled) return;
        setBorrowerAccounts(accts);
        setDisburseAccountId(accts.length > 0 ? accts[0].account_id : '');
      })
      .catch(() => {
        if (cancelled) return;
        setBorrowerAccounts([]);
        setDisburseAccountId('');
      });
    return () => {
      cancelled = true;
    };
  }, [borrowerId, accounts]);

  const emiDetails = useMemo(() => {
    const P = parseFloat(principal) || 0;
    const annualRate = parseFloat(interestRate) || 0;
    const n = parseInt(termMonths, 10) || 1;
    if (P <= 0 || n <= 0) return { emi: 0, totalPayment: 0, totalInterest: 0 };
    const r = annualRate / 12 / 100;
    if (r === 0) return { emi: P / n, totalPayment: P, totalInterest: 0 };
    const factor = Math.pow(1 + r, n);
    const emi = (P * r * factor) / (factor - 1);
    const totalPayment = emi * n;
    const totalInterest = totalPayment - P;
    return { emi, totalPayment, totalInterest };
  }, [principal, interestRate, termMonths]);

  const handleApplyLoan = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const data = await api.applyLoan({
        customer_id: borrowerId,
        account_id: disburseAccountId,
        loan_type: loanType,
        principal_amount: parseFloat(principal),
        interest_rate: parseFloat(interestRate),
        term_months: parseInt(termMonths, 10),
      });

      notify(`Loan applied successfully! Loan Number: ${data.loan_number}`);
      onSuccess();
    } catch (err) {
      notify(err.message, 'error');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <div className="lg:col-span-2 bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl">
        <h2 className="text-base font-bold text-white mb-1 flex items-center gap-2">
          <i className="fa-solid fa-file-signature text-sky-400"></i>
          Loan Application & Servicing
        </h2>
        <p className="text-xs text-slate-400 mb-6">
          Automated underwriting and direct disbursement into checking/savings accounts
        </p>

        <form onSubmit={handleApplyLoan} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-400 mb-1">Borrower</label>
              <select
                value={borrowerId}
                onChange={(e) => setBorrowerId(e.target.value)}
                className="w-full bg-slate-800 border border-slate-700 text-white rounded-xl px-3 py-2 text-xs focus:ring-2 focus:ring-indigo-500 outline-none"
              >
                {customers.map((c) => (
                  <option key={c.customer_id} value={c.customer_id}>
                    {c.full_name} ({c.email})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-400 mb-1">Disbursement Account</label>
              <select
                value={disburseAccountId}
                onChange={(e) => setDisburseAccountId(e.target.value)}
                className="w-full bg-slate-800 border border-slate-700 text-white rounded-xl px-3 py-2 text-xs focus:ring-2 focus:ring-indigo-500 outline-none"
              >
                {borrowerAccounts.length === 0 ? (
                  <option value="">No accounts found</option>
                ) : (
                  borrowerAccounts.map((a) => (
                    <option key={a.account_id} value={a.account_id}>
                      {a.account_number} ({a.account_type})
                    </option>
                  ))
                )}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-400 mb-1">Loan Category</label>
              <select
                value={loanType}
                onChange={(e) => setLoanType(e.target.value)}
                className="w-full bg-slate-800 border border-slate-700 text-white rounded-xl px-3 py-2 text-xs focus:ring-2 focus:ring-indigo-500 outline-none"
              >
                {['PERSONAL', 'HOME', 'AUTO', 'EDUCATION', 'BUSINESS'].map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-400 mb-1">Principal Amount (₹)</label>
              <input
                type="number"
                step="1000"
                min="5000"
                required
                value={principal}
                onChange={(e) => setPrincipal(e.target.value)}
                className="w-full bg-slate-800 border border-slate-700 text-white rounded-xl px-3 py-2 text-xs focus:ring-2 focus:ring-indigo-500 outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-400 mb-1">Interest Rate (% p.a.)</label>
              <input
                type="number"
                step="0.1"
                min="1"
                max="50"
                required
                value={interestRate}
                onChange={(e) => setInterestRate(e.target.value)}
                className="w-full bg-slate-800 border border-slate-700 text-white rounded-xl px-3 py-2 text-xs focus:ring-2 focus:ring-indigo-500 outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-400 mb-1">
              Term Duration: {termMonths} Months
            </label>
            <input
              type="range"
              min="6"
              max="120"
              step="6"
              value={termMonths}
              onChange={(e) => setTermMonths(e.target.value)}
              className="w-full accent-indigo-500 cursor-pointer"
            />
          </div>

          <div className="pt-3">
            <button
              type="submit"
              disabled={submitting}
              className="w-full py-3 rounded-xl bg-gradient-to-r from-sky-500 to-indigo-600 hover:opacity-90 text-white text-sm font-bold shadow-lg shadow-indigo-600/20 transition flex items-center justify-center gap-2"
            >
              {submitting ? 'Submitting...' : 'Submit Loan Application'}
            </button>
          </div>
        </form>
      </div>

      {/* EMI Calculator */}
      <div className="bg-gradient-to-br from-indigo-950/60 to-slate-900 border border-indigo-900/40 rounded-2xl p-6 shadow-xl flex flex-col justify-between">
        <div>
          <div className="flex items-center gap-2 mb-4">
            <div className="w-8 h-8 rounded-lg bg-indigo-500/20 text-indigo-400 flex items-center justify-center text-sm">
              <i className="fa-solid fa-calculator"></i>
            </div>
            <h3 className="font-bold text-white text-sm">Live EMI Amortization</h3>
          </div>

          <div className="space-y-4">
            <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4">
              <span className="text-xs text-slate-400">Monthly Installment (EMI)</span>
              <div className="text-2xl font-black text-emerald-400 mt-1 flex items-baseline gap-1">
                <span className="text-sm">₹</span>
                <span>{Math.round(emiDetails.emi).toLocaleString('en-IN')}</span>
                <span className="text-xs font-normal text-slate-400">/mo</span>
              </div>
            </div>

            <div className="space-y-2 text-xs">
              <div className="flex justify-between py-1 border-b border-slate-800/80">
                <span className="text-slate-400">Principal Borrowed</span>
                <span className="font-semibold text-slate-200">
                  ₹{parseFloat(principal).toLocaleString('en-IN')}
                </span>
              </div>
              <div className="flex justify-between py-1 border-b border-slate-800/80">
                <span className="text-slate-400">Total Interest Payable</span>
                <span className="font-semibold text-indigo-300">
                  ₹{Math.round(emiDetails.totalInterest).toLocaleString('en-IN')}
                </span>
              </div>
              <div className="flex justify-between py-1 border-b border-slate-800/80">
                <span className="text-slate-400">Total Repayment Amount</span>
                <span className="font-bold text-white">
                  ₹{Math.round(emiDetails.totalPayment).toLocaleString('en-IN')}
                </span>
              </div>
            </div>
          </div>
        </div>

        <div className="mt-6 pt-4 border-t border-slate-800 text-[11px] text-slate-500 flex items-center gap-1.5">
          <i className="fa-solid fa-circle-info text-indigo-400"></i>
          Calculated using reducing balance method.
        </div>
      </div>
    </div>
  );
}
