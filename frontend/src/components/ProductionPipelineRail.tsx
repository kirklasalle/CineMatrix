import React, { useEffect, useState } from 'react';
import {
    FileText, BookOpen, Users, Film, Mic, Sparkles,
    CheckCircle2, ArrowRight, Package, Loader2
} from 'lucide-react';
import { API_BASE, apiFetch, getErrorMessage } from '../utils/api';
import { ApiErrorNotice } from './ApiErrorNotice';

export type PipelineStageView = 'upload' | 'story_doctor' | 'characters' | 'gallery' | 'table_read' | 'graphic_novel';

interface ProductionStatus {
    project_id: string;
    project_name: string;
    scene_count: number;
    frame_count: number;
    rendered_frame_count: number;
    character_count: number;
    has_animatic_reel: boolean;
    pacing_grade: string;
    act_distribution: {
        act_1: number;
        act_2a: number;
        act_2b: number;
        act_3: number;
    };
    stages: {
        script_ingested: boolean;
        story_doctor_ready: boolean;
        cast_ready: boolean;
        storyboard_ready: boolean;
        frames_rendered: boolean;
        pitch_ready: boolean;
    };
}

interface ProductionPipelineRailProps {
    projectId: string;
    currentView: PipelineStageView;
    onNavigate: (view: PipelineStageView) => void;
}

const STAGES: { id: PipelineStageView; step: number; label: string; subtitle: string; icon: React.ComponentType<{ className?: string }> }[] = [
    { id: 'upload', step: 1, label: 'Script & Acts', subtitle: 'Ingest', icon: FileText },
    { id: 'story_doctor', step: 2, label: 'Story Doctor', subtitle: 'Acts I–III', icon: BookOpen },
    { id: 'characters', step: 3, label: 'Cast & Look-Book', subtitle: 'Voices & Visuals', icon: Users },
    { id: 'gallery', step: 4, label: 'Storyboard & Reel', subtitle: 'Shots & 24 FPS', icon: Film },
    { id: 'table_read', step: 5, label: 'Table Read & Sound', subtitle: 'Audio & Score', icon: Mic },
    { id: 'graphic_novel', step: 6, label: 'Graphic Novel & Pitch', subtitle: 'Print & Delivery', icon: Sparkles },
];

export const ProductionPipelineRail: React.FC<ProductionPipelineRailProps> = ({
    projectId,
    currentView,
    onNavigate,
}) => {
    const [status, setStatus] = useState<ProductionStatus | null>(null);
    const [exportingBundle, setExportingBundle] = useState(false);
    const [statusError, setStatusError] = useState<string | null>(null);

    useEffect(() => {
        if (!projectId) return;
        let cancelled = false;
        apiFetch(`${API_BASE}/projects/${projectId}/production-status`)
            .then((response) => {
                if (!response.ok) throw new Error(`Production status request failed (HTTP ${response.status})`);
                return response.json();
            })
            .then(data => {
                if (!cancelled) {
                    setStatus(data);
                    setStatusError(null);
                }
            })
            .catch((error: unknown) => {
                if (!cancelled) {
                    console.error('Failed to load production status', error);
                    setStatusError(getErrorMessage(error));
                }
            });
        return () => {
            cancelled = true;
        };
    }, [projectId, currentView]);

    const currentIdx = STAGES.findIndex(s => s.id === currentView);
    const nextStage = currentIdx >= 0 && currentIdx < STAGES.length - 1 ? STAGES[currentIdx + 1] : null;

    const isStageComplete = (id: PipelineStageView): boolean => {
        if (!status) return false;
        switch (id) {
            case 'upload':
                return status.stages.script_ingested;
            case 'story_doctor':
                return status.stages.story_doctor_ready;
            case 'characters':
                return status.stages.cast_ready;
            case 'gallery':
                return status.stages.frames_rendered;
            case 'table_read':
                return status.stages.script_ingested && status.stages.cast_ready;
            case 'graphic_novel':
                return status.stages.pitch_ready;
            default:
                return false;
        }
    };

    const handleDownloadGreenlightBundle = async () => {
        setExportingBundle(true);
        try {
            const resp = await apiFetch(`${API_BASE}/projects/${projectId}/export/greenlight-package.zip`);
            if (!resp.ok) {
                alert('Analyze at least one scene before exporting the Greenlight Pitch Package.');
                return;
            }
            const blob = await resp.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `greenlight-pitch-package-${projectId.slice(0, 8)}.zip`;
            document.body.appendChild(a);
            a.click();
            a.remove();
            window.URL.revokeObjectURL(url);
        } catch (err) {
            console.error('Greenlight export failed', err);
        } finally {
            setExportingBundle(false);
        }
    };

    return (
        <div className="mb-6 rounded-2xl border border-indigo-500/20 bg-slate-900/70 backdrop-blur-xl px-4 py-3 space-y-3 shadow-lg shadow-black/20">
            {statusError && <ApiErrorNotice message={`Production progress is unavailable. ${statusError}`} />}
            <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2.5 min-w-0">
                    <span className="text-[10px] font-black uppercase tracking-widest px-2.5 py-0.5 rounded-full bg-indigo-500/15 text-indigo-300 border border-indigo-500/25 shrink-0">
                        All-Acts Production Path
                    </span>
                    {status && (
                        <span className="text-xs font-bold text-white truncate">
                            {status.project_name}
                            <span className="text-slate-400 font-normal ml-2">
                                {status.scene_count} scenes · {status.rendered_frame_count}/{status.frame_count} visuals · {status.pacing_grade}
                            </span>
                        </span>
                    )}
                </div>

                <div className="flex items-center gap-2 shrink-0">
                    {nextStage && (
                        <button
                            type="button"
                            onClick={() => onNavigate(nextStage.id)}
                            className="px-3 py-1.5 rounded-xl bg-indigo-600/25 hover:bg-indigo-600/40 border border-indigo-500/30 text-indigo-200 text-[11px] font-bold flex items-center gap-1.5 transition-all"
                        >
                            <span>Next: {nextStage.label}</span>
                            <ArrowRight className="w-3.5 h-3.5" />
                        </button>
                    )}

                    <button
                        type="button"
                        onClick={handleDownloadGreenlightBundle}
                        disabled={exportingBundle || !status?.stages.storyboard_ready}
                        title="Download unified Greenlight Pitch Package (.ZIP): Storyboard PDF, Coverage, Look-Book PDF, Shot List CSV, Fountain Script & Master Reel"
                        className="px-3 py-1.5 rounded-xl bg-gradient-to-r from-amber-500/20 to-rose-500/20 hover:from-amber-500/30 hover:to-rose-500/30 border border-amber-500/30 text-amber-200 text-[11px] font-bold flex items-center gap-1.5 disabled:opacity-40 transition-all"
                    >
                        {exportingBundle ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Package className="w-3.5 h-3.5" />}
                        <span>Greenlight Package</span>
                    </button>
                </div>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2">
                {STAGES.map(stage => {
                    const Icon = stage.icon;
                    const active = stage.id === currentView;
                    const done = isStageComplete(stage.id);
                    return (
                        <button
                            key={stage.id}
                            type="button"
                            onClick={() => onNavigate(stage.id)}
                            className={`text-left px-3 py-2 rounded-xl border transition-all flex items-center gap-2.5 ${
                                active
                                    ? 'bg-indigo-600/25 border-indigo-400/60 text-white shadow-md shadow-indigo-500/15'
                                    : done
                                        ? 'bg-emerald-500/10 border-emerald-500/20 text-slate-200 hover:border-emerald-400/40'
                                        : 'bg-slate-950/50 border-white/5 text-slate-400 hover:text-white hover:border-white/15'
                            }`}
                        >
                            <div className={`w-6 h-6 rounded-lg flex items-center justify-center shrink-0 ${
                                active ? 'bg-indigo-500 text-white' : done ? 'bg-emerald-500/20 text-emerald-400' : 'bg-white/5 text-slate-500'
                            }`}>
                                {done && !active ? <CheckCircle2 className="w-3.5 h-3.5" /> : <Icon className="w-3.5 h-3.5" />}
                            </div>
                            <div className="min-w-0">
                                <p className="text-[11px] font-bold leading-tight truncate">
                                    {stage.step}. {stage.label}
                                </p>
                                <p className="text-[9px] text-slate-400 truncate">{stage.subtitle}</p>
                            </div>
                        </button>
                    );
                })}
            </div>
        </div>
    );
};
