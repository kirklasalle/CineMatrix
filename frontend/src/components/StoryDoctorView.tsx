import React, { useEffect, useState } from 'react';
import {
    Sparkles, Activity, Send, Loader2, BookOpen, CheckCircle2,
    ArrowRight, MessageSquare, Award, AlertTriangle, Film, Mic
} from 'lucide-react';
import { API_BASE, apiFetch } from '../utils/api';

interface Beat {
    id: string;
    name: string;
    act: string;
    act_key?: string;
    target_pct: number;
    actual_pct?: number;
    confidence?: 'high' | 'medium' | 'low';
    description: string;
    matched_scene_number: number;
    scene_heading: string;
    scene_excerpt: string;
    intensity_score: number;
    intensity_type: string;
    moment_summary: string;
    image_path?: string;
}

interface ArcPoint {
    scene_number: number;
    heading: string;
    progress_pct: number;
    act_key?: string;
    tension_score: number;
    phase: string;
}

interface Coverage {
    title: string;
    scene_count: number;
    estimated_page_count: number;
    lead_characters: string[];
    cast_size: number;
    average_intensity: number;
    pacing_grade: string;
    pacing_score?: number;
    act_distribution: {
        act_1: number;
        act_2a: number;
        act_2b: number;
        act_3: number;
    };
    diagnostics?: string[];
    strengths: string[];
    recommendations: string[];
}

interface StoryDoctorViewProps {
    projectId: string | null;
    onJumpToScene?: (sceneNumber: number, targetView: 'gallery' | 'table_read') => void;
}

const ACT_TABS = [
    { key: 'all', label: 'All Acts (15 Beats)' },
    { key: 'act_1', label: 'Act I · Setup' },
    { key: 'act_2a', label: 'Act IIA · Promise' },
    { key: 'act_2b', label: 'Act IIB · Crisis' },
    { key: 'act_3', label: 'Act III · Finale' },
] as const;

export const StoryDoctorView: React.FC<StoryDoctorViewProps> = ({ projectId, onJumpToScene }) => {
    const [beats, setBeats] = useState<Beat[]>([]);
    const [arc, setArc] = useState<ArcPoint[]>([]);
    const [coverage, setCoverage] = useState<Coverage | null>(null);
    const [loading, setLoading] = useState(true);
    const [selectedBeat, setSelectedBeat] = useState<Beat | null>(null);
    const [activeActFilter, setActiveActFilter] = useState<string>('all');

    // Chat state
    const [chatMessages, setChatMessages] = useState<{ role: 'user' | 'assistant'; text: string }[]>([
        { role: 'assistant', text: "I'm your Oscar-grade Script Doctor. Select any Act I–III beat and ask me to punch up dialogue, sharpen subtext, or elevate third-act stakes." }
    ]);
    const [inputMessage, setInputMessage] = useState('');
    const [sendingChat, setSendingChat] = useState(false);
    const [applyingRewriteIdx, setApplyingRewriteIdx] = useState<number | null>(null);
    const [rewriteNotice, setRewriteNotice] = useState<string | null>(null);

    const handleApplyRewrite = async (text: string, idx: number) => {
        if (!projectId || !selectedBeat) return;
        setApplyingRewriteIdx(idx);
        try {
            const resp = await apiFetch(`/projects/${projectId}/scenes/${selectedBeat.matched_scene_number}/apply-rewrite`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ rewritten_content: text }),
            });
            if (resp.ok) {
                const data = await resp.json();
                setRewriteNotice(`Saved rewrite to Scene ${data.scene_number} (Script v${data.script_version})`);
                setTimeout(() => setRewriteNotice(null), 4000);
            }
        } catch (e) {
            console.error('Apply rewrite failed', e);
        } finally {
            setApplyingRewriteIdx(null);
        }
    };

    useEffect(() => {
        if (!projectId) {
            setLoading(false);
            return;
        }

        const loadAnalysis = async () => {
            setLoading(true);
            try {
                const [beatResp, arcResp, covResp] = await Promise.all([
                    fetch(`${API_BASE}/projects/${projectId}/analysis/beat-sheet`),
                    fetch(`${API_BASE}/projects/${projectId}/analysis/narrative-arc`),
                    fetch(`${API_BASE}/projects/${projectId}/analysis/coverage`),
                ]);

                if (beatResp.ok) {
                    const data = await beatResp.json();
                    setBeats(data.beats || []);
                    if (data.beats && data.beats.length > 0) {
                        setSelectedBeat(data.beats[0]);
                    }
                }
                if (arcResp.ok) {
                    const data = await arcResp.json();
                    setArc(data.arc || []);
                }
                if (covResp.ok) {
                    setCoverage(await covResp.json());
                }
            } catch (e) {
                console.error('Story doctor load error', e);
            } finally {
                setLoading(false);
            }
        };

        loadAnalysis();
    }, [projectId]);

    const handleSendMessage = async () => {
        if (!inputMessage.trim() || !projectId) return;

        const userText = inputMessage.trim();
        const nextHistory = [...chatMessages, { role: 'user' as const, text: userText }];
        setChatMessages(nextHistory);
        setInputMessage('');
        setSendingChat(true);

        try {
            const resp = await apiFetch(`/projects/${projectId}/analysis/story-doctor/chat`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    message: userText,
                    selected_beat_id: selectedBeat?.id,
                    scene_number: selectedBeat?.matched_scene_number,
                    history: nextHistory.slice(-6),
                }),
            });

            if (resp.ok) {
                const data = await resp.json();
                setChatMessages(prev => [...prev, { role: 'assistant', text: data.reply }]);
            } else {
                setChatMessages(prev => [...prev, { role: 'assistant', text: "Story Doctor engine is analyzing other scenes. Please try again." }]);
            }
        } catch (e: unknown) {
            const msg = e instanceof Error ? e.message : 'Unknown error';
            setChatMessages(prev => [...prev, { role: 'assistant', text: `Consultation error: ${msg}` }]);
        } finally {
            setSendingChat(false);
        }
    };

    const visibleBeats = activeActFilter === 'all'
        ? beats
        : beats.filter(b => (b.act_key || '').toLowerCase() === activeActFilter);

    if (!projectId) {
        return (
            <div className="text-center py-24 space-y-4">
                <BookOpen className="w-16 h-16 text-slate-700 mx-auto" />
                <h3 className="text-xl font-bold text-white">No Project Selected</h3>
                <p className="text-sm text-slate-500 max-w-md mx-auto">
                    Please select a project from the Projects Hub to review its Blake Snyder beat sheet and narrative tension curve.
                </p>
            </div>
        );
    }

    if (loading) {
        return (
            <div className="py-24 text-center space-y-3">
                <Loader2 className="w-8 h-8 text-indigo-500 animate-spin mx-auto" />
                <p className="text-sm text-slate-400">Analyzing screenplay structure &amp; 15-beat milestones...</p>
            </div>
        );
    }

    return (
        <div className="space-y-8 animate-in fade-in duration-500 max-w-7xl mx-auto">
            {/* Header */}
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
                <div>
                    <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full border border-indigo-500/20 bg-indigo-500/10 text-indigo-300 text-xs font-bold uppercase tracking-widest mb-1">
                        <Sparkles className="w-3.5 h-3.5" />
                        <span>Blake Snyder 15-Beat Structural Intelligence</span>
                    </div>
                    <h2 className="text-4xl font-black tracking-tight text-white">Story Doctor &amp; Beat Sheet</h2>
                    <p className="text-slate-400 text-sm">All-Acts pacing diagnostics, narrative tension graphing, and scene-grounded dramaturgy</p>
                </div>

                {coverage && (
                    <div className="flex items-center gap-3 bg-slate-900/60 border border-white/10 px-4 py-2.5 rounded-2xl shrink-0">
                        <Award className="w-6 h-6 text-amber-400" />
                        <div>
                            <p className="text-[9px] uppercase tracking-widest font-black text-slate-400">Pacing Grade</p>
                            <p className="text-sm font-black text-white">{coverage.pacing_grade}</p>
                        </div>
                    </div>
                )}
            </div>

            {/* Executive Coverage Summary (Act Distribution, Strengths, Recommendations) */}
            {coverage && (
                <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
                    {/* Act Breakdown & Telemetry */}
                    <div className="glass-morphism rounded-3xl border border-white/10 p-5 bg-slate-900/40 space-y-4">
                        <div className="flex items-center justify-between">
                            <h3 className="text-xs font-black uppercase tracking-widest text-indigo-400">Executive Coverage</h3>
                            <span className="text-[11px] font-mono text-slate-400">
                                ~{coverage.estimated_page_count} pp · {coverage.scene_count} scenes
                            </span>
                        </div>
                        <div className="grid grid-cols-4 gap-2 text-center">
                            <div className="rounded-xl bg-indigo-500/10 border border-indigo-500/20 p-2">
                                <p className="text-[9px] font-black text-indigo-300 uppercase">Act I</p>
                                <p className="text-lg font-black text-white">{coverage.act_distribution.act_1}</p>
                            </div>
                            <div className="rounded-xl bg-violet-500/10 border border-violet-500/20 p-2">
                                <p className="text-[9px] font-black text-violet-300 uppercase">Act IIA</p>
                                <p className="text-lg font-black text-white">{coverage.act_distribution.act_2a}</p>
                            </div>
                            <div className="rounded-xl bg-amber-500/10 border border-amber-500/20 p-2">
                                <p className="text-[9px] font-black text-amber-300 uppercase">Act IIB</p>
                                <p className="text-lg font-black text-white">{coverage.act_distribution.act_2b}</p>
                            </div>
                            <div className="rounded-xl bg-rose-500/10 border border-rose-500/20 p-2">
                                <p className="text-[9px] font-black text-rose-300 uppercase">Act III</p>
                                <p className="text-lg font-black text-white">{coverage.act_distribution.act_3}</p>
                            </div>
                        </div>
                        <div className="flex items-center justify-between text-xs text-slate-400 pt-1 border-t border-white/5">
                            <span>Cast: <strong className="text-white">{coverage.cast_size}</strong></span>
                            <span>Avg Intensity: <strong className="text-indigo-300">{coverage.average_intensity}/10</strong></span>
                        </div>
                    </div>

                    {/* Strengths */}
                    <div className="glass-morphism rounded-3xl border border-emerald-500/20 p-5 bg-emerald-950/15 space-y-2.5">
                        <h3 className="text-xs font-black uppercase tracking-widest text-emerald-400 flex items-center gap-1.5">
                            <CheckCircle2 className="w-3.5 h-3.5" />
                            <span>Measured Strengths</span>
                        </h3>
                        <ul className="space-y-1.5">
                            {coverage.strengths.map((s, idx) => (
                                <li key={idx} className="text-xs text-slate-200 leading-relaxed flex items-start gap-2">
                                    <span className="text-emerald-400 mt-0.5">•</span>
                                    <span>{s}</span>
                                </li>
                            ))}
                        </ul>
                    </div>

                    {/* Actionable Recommendations */}
                    <div className="glass-morphism rounded-3xl border border-amber-500/20 p-5 bg-amber-950/15 space-y-2.5">
                        <h3 className="text-xs font-black uppercase tracking-widest text-amber-400 flex items-center gap-1.5">
                            <AlertTriangle className="w-3.5 h-3.5" />
                            <span>Dramaturgy Notes</span>
                        </h3>
                        <ul className="space-y-1.5">
                            {coverage.recommendations.map((r, idx) => (
                                <li key={idx} className="text-xs text-slate-200 leading-relaxed flex items-start gap-2">
                                    <ArrowRight className="w-3 h-3 text-amber-400 shrink-0 mt-1" />
                                    <span>{r}</span>
                                </li>
                            ))}
                        </ul>
                    </div>
                </div>
            )}

            {/* Narrative Tension Graph */}
            {arc.length > 0 && (
                <div className="glass-morphism rounded-3xl border border-white/5 p-6 bg-slate-900/40 space-y-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                        <div>
                            <h3 className="text-base font-bold text-white flex items-center gap-2">
                                <Activity className="w-4 h-4 text-indigo-400" />
                                Narrative Tension &amp; Intensity Arc
                            </h3>
                            <p className="text-xs text-slate-500">Continuous dramatic volatility across scenes</p>
                        </div>
                        <div className="flex items-center gap-4 text-[10px] font-bold text-slate-400">
                            <span className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-indigo-500"></span> Act I (0-25%)</span>
                            <span className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-violet-500"></span> Act IIA (25-50%)</span>
                            <span className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-amber-500"></span> Act IIB (50-75%)</span>
                            <span className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-rose-500"></span> Act III (75-100%)</span>
                        </div>
                    </div>

                    {/* SVG Tension Arc Graph */}
                    <div className="h-44 w-full relative pt-2">
                        <svg className="w-full h-full overflow-visible" viewBox={`0 0 ${Math.max(100, arc.length * 50)} 100`} preserveAspectRatio="none">
                            <line x1="0" y1="20" x2={arc.length * 50} y2="20" stroke="#334155" strokeDasharray="2,4" strokeWidth="0.5" />
                            <line x1="0" y1="50" x2={arc.length * 50} y2="50" stroke="#334155" strokeDasharray="2,4" strokeWidth="0.5" />
                            <line x1="0" y1="80" x2={arc.length * 50} y2="80" stroke="#334155" strokeDasharray="2,4" strokeWidth="0.5" />

                            <polyline
                                fill="none"
                                stroke="url(#arcGradient)"
                                strokeWidth="3"
                                strokeLinecap="round"
                                strokeLinejoin="round"
                                points={arc.map((p, i) => `${i * 50 + 25},${100 - (p.tension_score * 9)}`).join(' ')}
                            />

                            {arc.map((p, i) => (
                                <circle
                                    key={i}
                                    cx={i * 50 + 25}
                                    cy={100 - (p.tension_score * 9)}
                                    r="4"
                                    className="fill-indigo-400 stroke-slate-900 stroke-2 hover:r-6 transition-all cursor-pointer"
                                >
                                    <title>{`Scene ${p.scene_number}: ${p.heading} (${p.tension_score}/10)`}</title>
                                </circle>
                            ))}

                            <defs>
                                <linearGradient id="arcGradient" x1="0%" y1="0%" x2="100%" y2="0%">
                                    <stop offset="0%" stopColor="#6366f1" />
                                    <stop offset="35%" stopColor="#8b5cf6" />
                                    <stop offset="70%" stopColor="#f59e0b" />
                                    <stop offset="100%" stopColor="#f43f5e" />
                                </linearGradient>
                            </defs>
                        </svg>
                    </div>
                </div>
            )}

            {/* Main Content Layout: Beats Grid + Story Doctor Chat */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                {/* 15 Beats List (2 columns wide) */}
                <div className="lg:col-span-2 space-y-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                        <h3 className="text-xl font-bold text-white">15 Screenplay Milestones</h3>
                        <div className="flex items-center gap-1.5 flex-wrap">
                            {ACT_TABS.map(tab => (
                                <button
                                    key={tab.key}
                                    onClick={() => setActiveActFilter(tab.key)}
                                    className={`px-2.5 py-1 rounded-lg text-[10px] font-bold transition-all border ${
                                        activeActFilter === tab.key
                                            ? 'bg-indigo-600 text-white border-indigo-500'
                                            : 'bg-slate-900/60 text-slate-400 border-white/5 hover:text-white'
                                    }`}
                                >
                                    {tab.label}
                                </button>
                            ))}
                        </div>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                        {visibleBeats.map((beat) => (
                            <div
                                key={beat.id}
                                onClick={() => setSelectedBeat(beat)}
                                className={`p-4 rounded-2xl border transition-all cursor-pointer flex flex-col justify-between ${selectedBeat?.id === beat.id
                                    ? 'bg-indigo-600/15 border-indigo-500/60 shadow-lg shadow-indigo-500/10'
                                    : 'bg-slate-900/40 border-white/5 hover:border-white/20'
                                    }`}
                            >
                                <div className="space-y-1.5">
                                    <div className="flex items-center justify-between">
                                        <span className="text-[9px] font-black uppercase tracking-widest text-indigo-400">
                                            {beat.act} &middot; {beat.target_pct}%
                                        </span>
                                        <span className="text-[10px] font-mono px-2 py-0.5 rounded-md bg-white/5 text-slate-300">
                                            Scene {beat.matched_scene_number}
                                        </span>
                                    </div>
                                    <h4 className="font-bold text-white text-sm">{beat.name}</h4>
                                    <p className="text-xs text-slate-400 line-clamp-2">{beat.description}</p>
                                </div>

                                <div className="pt-2 mt-2 border-t border-white/5 flex items-center justify-between text-[10px] text-slate-500 gap-2">
                                    <span className="truncate max-w-[150px]">{beat.scene_heading}</span>
                                    <div className="flex items-center gap-2 shrink-0">
                                        {onJumpToScene && (
                                            <>
                                                <button
                                                    type="button"
                                                    onClick={(e) => {
                                                        e.stopPropagation();
                                                        onJumpToScene(beat.matched_scene_number, 'gallery');
                                                    }}
                                                    title="Jump to this scene in Storyboard Gallery"
                                                    className="p-1 rounded-md bg-white/5 hover:bg-indigo-500/20 text-slate-300 hover:text-indigo-300"
                                                >
                                                    <Film className="w-3 h-3" />
                                                </button>
                                                <button
                                                    type="button"
                                                    onClick={(e) => {
                                                        e.stopPropagation();
                                                        onJumpToScene(beat.matched_scene_number, 'table_read');
                                                    }}
                                                    title="Jump to this scene in Table Read"
                                                    className="p-1 rounded-md bg-white/5 hover:bg-cyan-500/20 text-slate-300 hover:text-cyan-300"
                                                >
                                                    <Mic className="w-3 h-3" />
                                                </button>
                                            </>
                                        )}
                                        <span className="font-bold text-indigo-400">{Math.round(beat.intensity_score * 10)}% Int</span>
                                    </div>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>

                {/* Story Doctor Interactive Chat Panel */}
                <div className="space-y-4 flex flex-col h-full">
                    <h3 className="text-xl font-bold text-white flex items-center gap-2">
                        <MessageSquare className="w-5 h-5 text-indigo-400" />
                        Story Doctor Studio
                    </h3>

                    <div className="glass-morphism rounded-3xl border border-white/10 bg-slate-900/50 flex-1 flex flex-col overflow-hidden min-h-[500px]">
                        {selectedBeat && (
                            <div className="p-4 bg-slate-950/60 border-b border-white/5 space-y-1">
                                <div className="flex items-center justify-between">
                                    <span className="text-[9px] font-black uppercase tracking-widest text-indigo-400">Active Beat Focus</span>
                                    <span className="text-[9px] text-slate-500">Scene {selectedBeat.matched_scene_number}</span>
                                </div>
                                <p className="text-xs font-bold text-white">{selectedBeat.name}</p>
                                <p className="text-[11px] text-slate-400 italic line-clamp-1">{selectedBeat.scene_heading}</p>
                            </div>
                        )}

                        {rewriteNotice && (
                            <div className="px-4 py-2 bg-emerald-500/15 border-b border-emerald-500/25 text-[11px] font-bold text-emerald-300 flex items-center gap-1.5">
                                <CheckCircle2 className="w-3.5 h-3.5" />
                                <span>{rewriteNotice}</span>
                            </div>
                        )}

                        <div className="flex-1 p-4 space-y-3 overflow-y-auto max-h-[380px]">
                            {chatMessages.map((msg, idx) => (
                                <div
                                    key={idx}
                                    className={`flex flex-col ${msg.role === 'user' ? 'items-end' : 'items-start'}`}
                                >
                                    <div
                                        className={`max-w-[85%] rounded-2xl p-3 text-xs leading-relaxed whitespace-pre-wrap ${msg.role === 'user'
                                            ? 'bg-indigo-600 text-white font-medium rounded-br-none'
                                            : 'bg-slate-800 text-slate-200 rounded-bl-none border border-white/5'
                                            }`}
                                    >
                                        {msg.text}
                                    </div>
                                    <div className="flex items-center gap-2 mt-1 px-1">
                                        <span className="text-[9px] text-slate-600">
                                            {msg.role === 'user' ? 'Writer' : 'Oscar Story Doctor'}
                                        </span>
                                        {msg.role === 'assistant' && idx > 0 && selectedBeat && (
                                            <button
                                                type="button"
                                                onClick={() => handleApplyRewrite(msg.text, idx)}
                                                disabled={applyingRewriteIdx === idx}
                                                className="text-[9px] font-bold text-emerald-400 hover:text-emerald-300 disabled:opacity-40"
                                            >
                                                {applyingRewriteIdx === idx ? 'Saving...' : `Apply to Scene ${selectedBeat.matched_scene_number}`}
                                            </button>
                                        )}
                                    </div>
                                </div>
                            ))}
                            {sendingChat && (
                                <div className="flex items-center gap-2 text-xs text-indigo-400 bg-indigo-500/10 p-2.5 rounded-xl border border-indigo-500/20 w-fit">
                                    <Loader2 className="w-3.5 h-3.5 animate-spin" />
                                    <span>Script Doctor consulting scene &amp; beat principles...</span>
                                </div>
                            )}
                        </div>

                        <div className="p-3 border-t border-white/5 bg-slate-950/60 flex gap-2">
                            <input
                                type="text"
                                value={inputMessage}
                                onChange={(e) => setInputMessage(e.target.value)}
                                onKeyDown={(e) => e.key === 'Enter' && handleSendMessage()}
                                placeholder="Ask about this beat's pacing, subtext, or twists..."
                                className="flex-1 bg-slate-900 border border-white/10 rounded-xl px-3 py-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500"
                            />
                            <button
                                onClick={handleSendMessage}
                                disabled={sendingChat || !inputMessage.trim()}
                                className="p-2 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-40 text-white rounded-xl transition-all"
                            >
                                <Send className="w-4 h-4" />
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
};
