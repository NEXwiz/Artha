const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export async function sendMessage(message, useBaseline = false) {
  const res = await fetch(`${API_BASE}/api/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, use_baseline: useBaseline }),
  });
  if (!res.ok) throw new Error(`Chat failed: ${res.status}`);
  return res.json();
}

export async function getTransactions(params = {}) {
  const qs = new URLSearchParams(params).toString();
  const res = await fetch(`${API_BASE}/api/transactions?${qs}`);
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
  return res.json();
}

export async function getSpendingSummary(params = {}) {
  const qs = new URLSearchParams(params).toString();
  const res = await fetch(`${API_BASE}/api/spending-summary?${qs}`);
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
  return res.json();
}

export async function getAccountSummary() {
  const res = await fetch(`${API_BASE}/api/account`);
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
  return res.json();
}

export async function getAnomalies() {
  const res = await fetch(`${API_BASE}/api/anomalies`);
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
  return res.json();
}

export async function getMemories() {
  const res = await fetch(`${API_BASE}/api/memories`);
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
  return res.json();
}

export async function deleteMemory(id) {
  const res = await fetch(`${API_BASE}/api/memories/${id}`, { method: 'DELETE' });
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
  return res.json();
}

export async function getBudgets() {
  const res = await fetch(`${API_BASE}/api/budgets`);
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
  return res.json();
}

export async function getHealth() {
  const res = await fetch(`${API_BASE}/api/health`);
  if (!res.ok) throw new Error(`Failed: ${res.status}`);
  return res.json();
}
