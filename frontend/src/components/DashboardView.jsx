import { useState, useEffect } from 'react';
import { PieChart, Pie, Cell, BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, LineChart, Line, CartesianGrid, Legend } from 'recharts';
import { TrendingDown, TrendingUp, Wallet, ArrowUpRight } from 'lucide-react';
import { getSpendingSummary, getAccountSummary, getTransactions } from '../api/client';

const COLORS = ['#10b981', '#3b82f6', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899', '#14b8a6', '#f97316'];

export default function DashboardView() {
  const [categoryData, setCategoryData] = useState([]);
  const [monthlyData, setMonthlyData] = useState([]);
  const [merchantData, setMerchantData] = useState([]);
  const [account, setAccount] = useState(null);
  const [totalSpent, setTotalSpent] = useState(0);
  const [recentTxns, setRecentTxns] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => { loadData(); }, []);

  async function loadData() {
    try {
      const [catRes, monthRes, merchantRes, accRes, txnRes] = await Promise.all([
        getSpendingSummary({ group_by: 'category' }),
        getSpendingSummary({ group_by: 'month' }),
        getSpendingSummary({ group_by: 'merchant' }),
        getAccountSummary(),
        getTransactions({ start_date: '2026-04-01', end_date: '2026-04-30' }),
      ]);

      setTotalSpent(catRes.total_spent);
      setCategoryData(Object.entries(catRes.breakdown).map(([name, v]) => ({
        name, value: v.total, count: v.count,
      })));
      setMonthlyData(Object.entries(monthRes.breakdown).map(([name, v]) => ({
        name, total: v.total,
      })));
      setMerchantData(Object.entries(merchantRes.breakdown).slice(0, 8).map(([name, v]) => ({
        name: name.length > 12 ? name.slice(0, 12) + '...' : name,
        total: v.total,
      })));
      setAccount(accRes);
      setRecentTxns((txnRes.transactions || []).slice(-10).reverse());
    } catch (err) {
      console.error('Dashboard load error:', err);
    } finally {
      setLoading(false);
    }
  }

  if (loading) return <div className="empty-state"><div className="loading-dots"><span /><span /><span /></div></div>;

  const numCategories = categoryData.length;
  const avgDaily = totalSpent / 89; // ~89 days in Feb-Apr
  const topCategory = categoryData[0]?.name || 'N/A';

  return (
    <div>
      <div className="stats-grid">
        <div className="glass-card stat-card">
          <div className="stat-label">Total Spent (Feb–Apr)</div>
          <div className="stat-value" style={{ color: 'var(--accent-red)' }}>₹{totalSpent.toLocaleString('en-IN')}</div>
          <div className="stat-sub"><TrendingDown size={12} style={{ display: 'inline' }} /> Across {numCategories} categories</div>
        </div>
        <div className="glass-card stat-card">
          <div className="stat-label">Current Balance</div>
          <div className="stat-value" style={{ color: 'var(--accent-emerald)' }}>₹{account ? Number(account.current_balance).toLocaleString('en-IN') : '—'}</div>
          <div className="stat-sub">{account?.account_type} • {account?.bank_branch}</div>
        </div>
        <div className="glass-card stat-card">
          <div className="stat-label">Avg Daily Spend</div>
          <div className="stat-value" style={{ color: 'var(--accent-amber)' }}>₹{avgDaily.toLocaleString('en-IN', { maximumFractionDigits: 0 })}</div>
          <div className="stat-sub">Over 89 days</div>
        </div>
        <div className="glass-card stat-card">
          <div className="stat-label">Top Category</div>
          <div className="stat-value" style={{ color: 'var(--accent-blue)', fontSize: 20 }}>{topCategory}</div>
          <div className="stat-sub">₹{categoryData[0]?.value?.toLocaleString('en-IN') || 0}</div>
        </div>
      </div>

      <div className="charts-grid">
        <div className="glass-card chart-card">
          <h3>📊 Spending by Category</h3>
          <ResponsiveContainer width="100%" height={280}>
            <PieChart>
              <Pie data={categoryData} cx="50%" cy="50%" outerRadius={100} innerRadius={50}
                   dataKey="value" paddingAngle={3} stroke="none">
                {categoryData.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
              </Pie>
              <Tooltip formatter={(v) => `₹${v.toLocaleString('en-IN')}`}
                       contentStyle={{ background: '#1e293b', border: '1px solid #334155', borderRadius: 8, color: '#f1f5f9' }} />
              <Legend wrapperStyle={{ fontSize: 11, color: '#94a3b8' }} />
            </PieChart>
          </ResponsiveContainer>
        </div>

        <div className="glass-card chart-card">
          <h3>📈 Monthly Trend</h3>
          <ResponsiveContainer width="100%" height={280}>
            <LineChart data={monthlyData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="name" stroke="#64748b" fontSize={12} />
              <YAxis stroke="#64748b" fontSize={12} tickFormatter={v => `₹${(v/1000).toFixed(0)}K`} />
              <Tooltip formatter={(v) => `₹${v.toLocaleString('en-IN')}`}
                       contentStyle={{ background: '#1e293b', border: '1px solid #334155', borderRadius: 8, color: '#f1f5f9' }} />
              <Line type="monotone" dataKey="total" stroke="#10b981" strokeWidth={3} dot={{ fill: '#10b981', r: 5 }} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="glass-card chart-card" style={{ marginBottom: 24 }}>
        <h3>🏪 Top Merchants</h3>
        <ResponsiveContainer width="100%" height={280}>
          <BarChart data={merchantData} layout="vertical">
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis type="number" stroke="#64748b" fontSize={12} tickFormatter={v => `₹${(v/1000).toFixed(0)}K`} />
            <YAxis type="category" dataKey="name" stroke="#64748b" fontSize={11} width={100} />
            <Tooltip formatter={(v) => `₹${v.toLocaleString('en-IN')}`}
                     contentStyle={{ background: '#1e293b', border: '1px solid #334155', borderRadius: 8, color: '#f1f5f9' }} />
            <Bar dataKey="total" fill="#3b82f6" radius={[0, 6, 6, 0]} barSize={20} />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="glass-card chart-card">
        <h3>📋 Recent Transactions (April)</h3>
        <table className="txn-table">
          <thead>
            <tr><th>Date</th><th>Merchant</th><th>Category</th><th>Amount</th><th>Type</th></tr>
          </thead>
          <tbody>
            {recentTxns.map((t, i) => (
              <tr key={i}>
                <td>{t.txnTimestamp?.slice(0, 10)}</td>
                <td>{t.merchant}</td>
                <td>{t.category}</td>
                <td className={t.type === 'DEBIT' ? 'amount-debit' : 'amount-credit'}>
                  {t.type === 'DEBIT' ? '-' : '+'}₹{t.amount?.toLocaleString('en-IN')}
                </td>
                <td>{t.type}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
