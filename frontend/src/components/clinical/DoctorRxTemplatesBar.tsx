"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Copy, Pencil, Plus, Trash2, X } from "lucide-react";
import { Button } from "@/components/ui";
import type { AdministrationRoute } from "@/lib/api";

export interface RxTemplateDraft {
  label: string;
  medication_name: string;
  generic_name?: string;
  brand_name?: string;
  strength?: string;
  form: string;
  route: string;
  dose_quantity: number;
  dose_unit: string;
  frequency: number;
  meal_timing: string;
  duration_days: number;
  dispense_quantity: number;
  dispense_unit: string;
  indication?: string;
  notes?: string;
}

export interface SavedRxTemplate extends RxTemplateDraft {
  id: string;
  doctor_id: string;
}

export interface StarterTemplateItem {
  id: string;
  label: string;
  drugId: string;
  frequency: number;
  mealTiming: string;
  days: number;
  indication: string;
}

interface Props {
  starterTemplates: StarterTemplateItem[];
  getCurrentDraft: () => RxTemplateDraft;
  getStarterDraft: (starter: StarterTemplateItem) => RxTemplateDraft | null;
  onApplyStarter: (starter: StarterTemplateItem) => void;
  onApplySaved: (tpl: SavedRxTemplate) => void;
}

const EMPTY_DRAFT: RxTemplateDraft = {
  label: "",
  medication_name: "",
  generic_name: "",
  brand_name: "",
  strength: "",
  form: "tablet",
  route: "oral" as AdministrationRoute,
  dose_quantity: 1,
  dose_unit: "mg",
  frequency: 1,
  meal_timing: "after_meals",
  duration_days: 5,
  dispense_quantity: 5,
  dispense_unit: "tablets",
  indication: "",
  notes: "",
};

export function DoctorRxTemplatesBar({
  starterTemplates,
  getCurrentDraft,
  getStarterDraft,
  onApplyStarter,
  onApplySaved,
}: Props) {
  const [items, setItems] = useState<SavedRxTemplate[]>([]);
  const [editorOpen, setEditorOpen] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [draft, setDraft] = useState<RxTemplateDraft>(EMPTY_DRAFT);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const res = await fetch("/api/v1/rx-templates", { credentials: "include" });
      if (res.ok) setItems((await res.json()).data || []);
    } catch {
      // Keep starter defaults usable if API is unreachable
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const openEditor = (next: RxTemplateDraft, id: string | null = null) => {
    setDraft(next);
    setEditingId(id);
    setMsg(null);
    setEditorOpen(true);
  };

  const handleSave = async () => {
    if (!draft.label.trim() || !draft.medication_name.trim()) {
      setMsg("Template label and medicine name are required.");
      return;
    }
    setSaving(true);
    setMsg(null);
    try {
      const url = editingId ? `/api/v1/rx-templates/${editingId}` : "/api/v1/rx-templates";
      const res = await fetch(url, {
        method: editingId ? "PATCH" : "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          ...draft,
          label: draft.label.trim(),
          medication_name: draft.medication_name.trim(),
          generic_name: draft.generic_name?.trim() || undefined,
          brand_name: draft.brand_name?.trim() || undefined,
          strength: draft.strength?.trim() || undefined,
          indication: draft.indication?.trim() || undefined,
          notes: draft.notes?.trim() || undefined,
        }),
      });
      if (!res.ok) {
        const json = await res.json().catch(() => ({}));
        setMsg(json.message || `Could not save template (${res.status}).`);
        return;
      }
      setEditorOpen(false);
      setEditingId(null);
      await load();
    } catch {
      setMsg("Network error saving template.");
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (tpl: SavedRxTemplate) => {
    if (!window.confirm(`Delete template "${tpl.label}"?`)) return;
    const res = await fetch(`/api/v1/rx-templates/${tpl.id}`, {
      method: "DELETE",
      credentials: "include",
    });
    if (res.ok) load();
  };

  const inputCls = "h-8 px-2 rounded-md border border-[#d1d5db] bg-white text-xs text-[#111827] w-full";

  return (
    <div className="space-y-2.5 p-3 rounded-lg border border-[#e5e7eb] bg-[#f8fafc]">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-[11px] font-semibold text-[#111827]">
          My Custom Repeat Rx Templates (Private — synced to your account)
        </span>
        <div className="flex items-center gap-1.5">
          <Button type="button" variant="outline" size="sm" onClick={() => openEditor(getCurrentDraft())}>
            <Plus className="h-3 w-3 mr-1" /> Save Current Form
          </Button>
          <Button type="button" variant="outline" size="sm" onClick={() => openEditor(EMPTY_DRAFT)}>
            <Plus className="h-3 w-3 mr-1" /> Custom Drug
          </Button>
        </div>
      </div>

      {items.length === 0 ? (
        <p className="text-[11px] text-[#6b7280]">
          No personal templates yet — save the current form, add any specialty medicine (syrups, neuro, peds, cardio), or copy a starter below.
        </p>
      ) : (
        <div className="flex flex-wrap gap-1.5">
          {items.map((tpl) => (
            <div key={tpl.id} className="inline-flex items-center rounded-full border border-[#0b4d8c]/30 bg-white overflow-hidden">
              <button
                type="button"
                onClick={() => onApplySaved(tpl)}
                className="px-2.5 py-1 text-[11px] font-medium text-[#0b4d8c] hover:bg-[#eff6ff] cursor-pointer"
                title={`${tpl.medication_name} • ${tpl.frequency}x/day • ${tpl.duration_days}d`}
              >
                {tpl.label}
              </button>
              <button
                type="button"
                onClick={() => openEditor({ ...tpl }, tpl.id)}
                className="px-1.5 py-1 text-[#4b5563] hover:text-[#0b4d8c] hover:bg-[#eff6ff] cursor-pointer"
                title="Edit template"
                aria-label={`Edit ${tpl.label}`}
              >
                <Pencil className="h-3 w-3" />
              </button>
              <button
                type="button"
                onClick={() => handleDelete(tpl)}
                className="pr-2 pl-1 py-1 text-[#6b7280] hover:text-[#dc2626] hover:bg-[#fef2f2] cursor-pointer"
                title="Delete template"
                aria-label={`Delete ${tpl.label}`}
              >
                <Trash2 className="h-3 w-3" />
              </button>
            </div>
          ))}
        </div>
      )}

      <div className="space-y-1 pt-1 border-t border-[#e5e7eb]">
        <span className="block text-[10px] font-semibold text-[#6b7280] uppercase tracking-wide">
          Starter Defaults (click to apply • + to customize in My Templates)
        </span>
        <div className="flex flex-wrap gap-1.5">
          {starterTemplates.map((tpl) => (
            <div key={tpl.id} className="inline-flex items-center rounded-full border border-[#d1d5db] bg-white overflow-hidden">
              <button
                type="button"
                onClick={() => onApplyStarter(tpl)}
                className="px-2.5 py-1 text-[11px] font-medium text-[#374151] hover:bg-[#eff6ff] hover:text-[#0b4d8c] cursor-pointer"
              >
                {tpl.label}
              </button>
              <button
                type="button"
                onClick={() => {
                  const seeded = getStarterDraft(tpl);
                  if (seeded) openEditor(seeded);
                }}
                className="pr-2 pl-1 py-1 text-[#6b7280] hover:text-[#0b4d8c] hover:bg-[#eff6ff] cursor-pointer"
                title="Copy to My Templates"
                aria-label={`Copy ${tpl.label} to My Templates`}
              >
                <Copy className="h-3 w-3" />
              </button>
            </div>
          ))}
        </div>
      </div>

      {editorOpen && (
        <div className="p-3 rounded-lg border border-[#0b4d8c]/30 bg-white space-y-2.5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-[#0b4d8c]">
              {editingId ? "Edit Repeat Rx Template" : "New Repeat Rx Template"}
            </span>
            <button type="button" onClick={() => setEditorOpen(false)} className="text-[#6b7280] hover:text-[#111827] cursor-pointer">
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
          {msg && <p className="text-[11px] text-[#dc2626]">{msg}</p>}
          <div className="grid sm:grid-cols-3 gap-2">
            <input value={draft.label} onChange={(e) => setDraft({ ...draft, label: e.target.value })} className={inputCls} placeholder="Chip Label * (e.g. Peds Fever)" />
            <input value={draft.medication_name} onChange={(e) => setDraft({ ...draft, medication_name: e.target.value })} className={inputCls} placeholder="Medicine Name * (free text OK)" />
            <input value={draft.brand_name || ""} onChange={(e) => setDraft({ ...draft, brand_name: e.target.value })} className={inputCls} placeholder="Indian Brand (e.g. Calpol / Levera)" />
            <input value={draft.generic_name || ""} onChange={(e) => setDraft({ ...draft, generic_name: e.target.value })} className={inputCls} placeholder="Generic Name" />
            <input value={draft.strength || ""} onChange={(e) => setDraft({ ...draft, strength: e.target.value })} className={inputCls} placeholder="Strength (e.g. 120mg/5ml)" />
            <select value={draft.route} onChange={(e) => setDraft({ ...draft, route: e.target.value })} className={inputCls}>
              <option value="oral">oral</option>
              <option value="inhalation">inhalation</option>
              <option value="topical">topical</option>
              <option value="intravenous">intravenous</option>
              <option value="intramuscular">intramuscular</option>
              <option value="ophthalmic">ophthalmic</option>
              <option value="other">other</option>
            </select>
            <select value={draft.frequency} onChange={(e) => setDraft({ ...draft, frequency: Number(e.target.value) })} className={inputCls}>
              <option value={1}>1x/day (1-0-0 / 0-0-1)</option>
              <option value={2}>2x/day (1-0-1)</option>
              <option value={3}>3x/day (1-1-1)</option>
              <option value={4}>4x/day (q6h / SOS)</option>
            </select>
            <select value={draft.meal_timing} onChange={(e) => setDraft({ ...draft, meal_timing: e.target.value })} className={inputCls}>
              <option value="before_meals">Before Meals (AC)</option>
              <option value="with_meals">With Meals (CC)</option>
              <option value="after_meals">After Meals (PC)</option>
              <option value="at_bedtime">At Bedtime (HS)</option>
              <option value="anytime">Anytime / As Directed</option>
            </select>
            <input type="number" min={1} max={365} value={draft.duration_days} onChange={(e) => setDraft({ ...draft, duration_days: Number(e.target.value) || 1 })} className={inputCls} placeholder="Duration (days)" />
            <input type="number" min={1} max={500} value={draft.dispense_quantity} onChange={(e) => setDraft({ ...draft, dispense_quantity: Number(e.target.value) || 1 })} className={inputCls} placeholder="Dispense Qty" />
            <input value={draft.dispense_unit} onChange={(e) => setDraft({ ...draft, dispense_unit: e.target.value })} className={inputCls} placeholder="Unit (tablets/bottle)" />
            <input value={draft.indication || ""} onChange={(e) => setDraft({ ...draft, indication: e.target.value })} className={inputCls} placeholder="Diagnosis / Indication" />
          </div>
          <input value={draft.notes || ""} onChange={(e) => setDraft({ ...draft, notes: e.target.value })} className={inputCls} placeholder="Instructions / Notes (e.g. Shake well before use)" />
          <div className="flex items-center gap-2">
            <Button type="button" variant="primary" size="sm" isLoading={saving} onClick={handleSave}>
              {editingId ? "Update Template" : "Save Template"}
            </Button>
            <Button type="button" variant="outline" size="sm" onClick={() => setEditorOpen(false)}>Cancel</Button>
          </div>
        </div>
      )}
    </div>
  );
}
