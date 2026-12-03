import React, { useState } from "react";
import { useAuth } from "../context/AuthContext";
import { api } from "../services/api";
import { Card, ErrorBanner, PageHeader } from "../components/ui/Primitives";

export function SettingsPage() {
  const { user, health, refreshUser } = useAuth();
  const [displayName, setDisplayName] = useState(user?.display_name || "");
  const [organization, setOrganization] = useState(user?.organization || "");
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSavedMsg(null);
    setSaving(true);
    try {
      await api.updateMe({
        display_name: displayName.trim(),
        organization: organization.trim(),
      });
      await refreshUser();
      setSavedMsg("Profile settings saved.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update settings.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="max-w-3xl space-y-6">
      <PageHeader
        title="Settings &amp; Account"
        subtitle="Manage your profile, inspect active backend configuration, and verify challenge status."
      />

      {error && <ErrorBanner message={error} />}
      {savedMsg && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          {savedMsg}
        </div>
      )}

      <Card>
        <h2 className="mb-4 text-base font-semibold text-navy-950">Account Profile</h2>
        <form onSubmit={handleSave} className="space-y-4">
          <div>
            <label htmlFor="settings-email" className="block text-xs font-medium text-slate-600">
              Email (read-only)
            </label>
            <input
              id="settings-email"
              type="email"
              disabled
              value={user?.email || ""}
              className="mt-1 w-full rounded-lg border border-slate-200 bg-slate-100 px-3 py-2 text-sm text-slate-600"
            />
          </div>
          <div>
            <label htmlFor="settings-name" className="block text-xs font-medium text-navy-900">
              Display Name
            </label>
            <input
              id="settings-name"
              type="text"
              required
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label htmlFor="settings-org" className="block text-xs font-medium text-navy-900">
              Organization / Team
            </label>
            <input
              id="settings-org"
              type="text"
              value={organization}
              onChange={(e) => setOrganization(e.target.value)}
              placeholder="e.g., Campus Engineering QA"
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <button
            type="submit"
            disabled={saving}
            className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
          >
            {saving ? "Saving..." : "Save Profile"}
          </button>
        </form>
      </Card>

      <Card>
        <h2 className="mb-3 text-base font-semibold text-navy-950">Runtime Environment Status</h2>
        <dl className="grid gap-3 text-xs sm:grid-cols-2">
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
            <dt className="text-slate-500">Persistence &amp; Auth Mode</dt>
            <dd className="mt-1 font-mono font-semibold text-navy-950">
              {health?.persistence_mode || "unknown"}
            </dd>
          </div>
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
            <dt className="text-slate-500">Assistant Mode</dt>
            <dd className="mt-1 font-mono font-semibold text-navy-950">
              {health?.assistant_mode || "unknown"}
            </dd>
          </div>
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 sm:col-span-2">
            <dt className="text-slate-500">Official Challenge Vertical</dt>
            <dd className="mt-1 font-mono font-semibold text-navy-950">
              {health?.challenge_vertical || "PENDING_OFFICIAL_CONFIRMATION"}
            </dd>
          </div>
        </dl>
      </Card>
    </div>
  );
}
