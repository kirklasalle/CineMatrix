import React, { useEffect, useState, useRef } from 'react';
import {
    Mic, Play, Square, Volume2, SkipForward, SkipBack, Loader2,
    Sparkles, Music, Zap, Download, VolumeX
} from 'lucide-react';
import { API_BASE, apiFetch, getErrorMessage } from '../utils/api';
import { ApiErrorNotice } from './ApiErrorNotice';

interface Cue {
    character: string;
    type: 'dialogue' | 'action';
    text: string;
    voice_id: string;
    start_time: number;
    end_time: number;
    duration: number;
}

interface SceneReadthrough {
    project_id: string;
    scene_number: number;
    heading: string;
    cues: Cue[];
    total_duration: number;
}

interface AudioPreset {
    id: string;
    name: string;
    description?: string;
    duration?: number;
}

const VOICE_BADGES: Record<string, string> = {
    alloy: 'bg-slate-500/20 text-slate-300 border-slate-500/30',
    echo: 'bg-blue-500/20 text-blue-300 border-blue-500/30',
    fable: 'bg-amber-500/20 text-amber-300 border-amber-500/30',
    onyx: 'bg-purple-500/20 text-purple-300 border-purple-500/30',
    nova: 'bg-rose-500/20 text-rose-300 border-rose-500/30',
    shimmer: 'bg-cyan-500/20 text-cyan-300 border-cyan-500/30',
};

const VOICE_PITCH: Record<string, number> = {
    alloy: 1.0,
    echo: 0.9,
    fable: 1.05,
    onyx: 0.72,
    nova: 1.18,
    shimmer: 1.28,
};

interface TableReadStudioProps {
    projectId: string | null;
    initialSceneNumber?: number;
}

export const TableReadStudio: React.FC<TableReadStudioProps> = ({ projectId, initialSceneNumber }) => {
    const [sceneNumber, setSceneNumber] = useState<number>(initialSceneNumber || 1);
    const [totalScenes, setTotalScenes] = useState<number>(1);
    const [readthrough, setReadthrough] = useState<SceneReadthrough | null>(null);
    const [loading, setLoading] = useState(false);
    const [loadError, setLoadError] = useState<string | null>(null);
    const [isPlaying, setIsPlaying] = useState(false);
    const [voicePlaybackEnabled, setVoicePlaybackEnabled] = useState(true);
    const [audioEngineLabel, setAudioEngineLabel] = useState<string>('Auto (OpenAI TTS → Local Voice)');
    const [currentTime, setCurrentTime] = useState(0.0);
    const [activeCueIndex, setActiveCueIndex] = useState<number | null>(null);
    const [auditioningIndex, setAuditioningIndex] = useState<number | null>(null);

    // Soundstage: Score & Foley SFX State (PROD-03)
    const [scorePresets, setScorePresets] = useState<AudioPreset[]>([]);
    const [sfxPresets, setSfxPresets] = useState<AudioPreset[]>([]);
    const [selectedScore, setSelectedScore] = useState<string>('cinematic_epic');
    const [scoreDuration, setScoreDuration] = useState<number>(12);
    const [selectedSfx, setSelectedSfx] = useState<string>('cinematic_boom');
    const [generatingScore, setGeneratingScore] = useState(false);
    const [generatingSfx, setGeneratingSfx] = useState(false);
    const [scoreAudioUrl, setScoreAudioUrl] = useState<string | null>(null);
    const [sfxAudioUrl, setSfxAudioUrl] = useState<string | null>(null);

    const activeCueRef = useRef<number | null>(null);
    const cueRefs = useRef<(HTMLDivElement | null)[]>([]);
    const isPlayingRef = useRef<boolean>(false);
    const currentAudioRef = useRef<HTMLAudioElement | null>(null);
    const ttsCacheRef = useRef<Map<string, string>>(new Map());

    useEffect(() => {
        if (initialSceneNumber && initialSceneNumber >= 1) {
            setSceneNumber(initialSceneNumber);
        }
    }, [initialSceneNumber]);

    // Load Soundstage presets once
    useEffect(() => {
        Promise.all([
            apiFetch(`${API_BASE}/audio/score-presets`).then(r => (r.ok ? r.json() : null)),
            apiFetch(`${API_BASE}/audio/sfx-presets`).then(r => (r.ok ? r.json() : null)),
        ])
            .then(([scoreData, sfxData]) => {
                if (scoreData?.presets) setScorePresets(scoreData.presets);
                if (sfxData?.presets) setSfxPresets(sfxData.presets);
            })
            .catch(() => {});
    }, []);

    useEffect(() => {
        if (!projectId) return;
        if (!initialSceneNumber) setSceneNumber(1);
        apiFetch(`${API_BASE}/projects/${projectId}/scenes`)
            .then(r => (r.ok ? r.json() : []))
            .then(list => setTotalScenes(Array.isArray(list) && list.length > 0 ? list.length : 1))
            .catch(() => setTotalScenes(1));
    }, [projectId, initialSceneNumber]);

    const stopAllPlayback = () => {
        isPlayingRef.current = false;
        setIsPlaying(false);
        if (currentAudioRef.current) {
            currentAudioRef.current.pause();
            currentAudioRef.current = null;
        }
        if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
            window.speechSynthesis.cancel();
        }
    };

    useEffect(() => {
        return () => stopAllPlayback();
    }, []);

    useEffect(() => {
        if (!projectId) return;
        stopAllPlayback();

        const fetchScene = async () => {
            setLoading(true);
            setLoadError(null);
            try {
                const resp = await apiFetch(`${API_BASE}/projects/${projectId}/readthrough/scene/${sceneNumber}`);
                if (!resp.ok) throw new Error(`Scene readthrough request failed (HTTP ${resp.status})`);
                const data = await resp.json();
                setReadthrough(data);
                setCurrentTime(0.0);
                setActiveCueIndex(0);
                activeCueRef.current = 0;
            } catch (e) {
                console.error('Table read fetch error', e);
                setLoadError(getErrorMessage(e));
            } finally {
                setLoading(false);
            }
        };

        fetchScene();
    }, [projectId, sceneNumber]);

    const speakCueBrowser = (cue: Cue): Promise<void> => {
        return new Promise((resolve) => {
            if (typeof window === 'undefined' || !('speechSynthesis' in window)) {
                setTimeout(resolve, Math.max(800, cue.duration * 1000));
                return;
            }
            window.speechSynthesis.cancel();
            const utter = new SpeechSynthesisUtterance(cue.text);
            utter.pitch = VOICE_PITCH[cue.voice_id] || 1.0;
            utter.rate = cue.type === 'action' ? 1.08 : 0.98;
            utter.onend = () => resolve();
            utter.onerror = () => resolve();
            window.speechSynthesis.speak(utter);
        });
    };

    const playSingleCueAudio = async (cue: Cue): Promise<void> => {
        if (!voicePlaybackEnabled) {
            await new Promise(res => setTimeout(res, Math.max(600, cue.duration * 1000)));
            return;
        }

        const cacheKey = `${cue.voice_id}:${cue.text}`;
        let audioUrl = ttsCacheRef.current.get(cacheKey);

        if (!audioUrl) {
            try {
                const resp = await apiFetch('/characters/audition', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        voice_id: cue.voice_id || 'alloy',
                        character_name: cue.character,
                        text: cue.text,
                    }),
                });
                const data = await resp.json();
                if (data.status === 'success' && data.audio_base64) {
                    audioUrl = `data:audio/mp3;base64,${data.audio_base64}`;
                    ttsCacheRef.current.set(cacheKey, audioUrl);
                    setAudioEngineLabel('OpenAI TTS-1 Studio Voices');
                }
            } catch {
                // Fall back to local browser speech synthesis
            }
        }

        if (audioUrl) {
            await new Promise<void>((resolve) => {
                const audio = new Audio(audioUrl);
                currentAudioRef.current = audio;
                audio.onended = () => {
                    currentAudioRef.current = null;
                    resolve();
                };
                audio.onerror = () => {
                    currentAudioRef.current = null;
                    resolve();
                };
                audio.play().catch(() => resolve());
            });
            return;
        }

        setAudioEngineLabel('Offline Web Speech Voice Engine');
        await speakCueBrowser(cue);
    };

    const runAudibleReadthrough = async (startIdx: number) => {
        if (!readthrough || readthrough.cues.length === 0) return;
        isPlayingRef.current = true;
        setIsPlaying(true);

        for (let idx = startIdx; idx < readthrough.cues.length; idx++) {
            if (!isPlayingRef.current) break;
            const cue = readthrough.cues[idx];
            activeCueRef.current = idx;
            setActiveCueIndex(idx);
            setCurrentTime(cue.start_time);
            cueRefs.current[idx]?.scrollIntoView({ behavior: 'smooth', block: 'center' });

            await playSingleCueAudio(cue);
            if (!isPlayingRef.current) break;
            setCurrentTime(cue.end_time);
        }

        isPlayingRef.current = false;
        setIsPlaying(false);
    };

    const handlePlayPause = () => {
        if (isPlaying) {
            stopAllPlayback();
        } else {
            const startIdx = activeCueRef.current !== null && readthrough && activeCueRef.current < readthrough.cues.length
                ? activeCueRef.current
                : 0;
            runAudibleReadthrough(startIdx);
        }
    };

    const handleAuditionLine = async (cue: Cue, idx: number) => {
        stopAllPlayback();
        setAuditioningIndex(idx);
        setActiveCueIndex(idx);
        activeCueRef.current = idx;
        try {
            await playSingleCueAudio(cue);
        } finally {
            setAuditioningIndex(null);
        }
    };

    const handleGenerateScore = async () => {
        setGeneratingScore(true);
        try {
            const resp = await apiFetch('/audio/score/generate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ preset: selectedScore, duration: scoreDuration }),
            });
            if (resp.ok) {
                const blob = await resp.blob();
                if (scoreAudioUrl) URL.revokeObjectURL(scoreAudioUrl);
                setScoreAudioUrl(URL.createObjectURL(blob));
            }
        } catch (e) {
            console.error('Score synthesis failed', e);
        } finally {
            setGeneratingScore(false);
        }
    };

    const handleGenerateSfx = async () => {
        setGeneratingSfx(true);
        try {
            const resp = await apiFetch('/audio/sfx/generate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ sfx: selectedSfx }),
            });
            if (resp.ok) {
                const blob = await resp.blob();
                if (sfxAudioUrl) URL.revokeObjectURL(sfxAudioUrl);
                setSfxAudioUrl(URL.createObjectURL(blob));
            }
        } catch (e) {
            console.error('SFX synthesis failed', e);
        } finally {
            setGeneratingSfx(false);
        }
    };

    if (!projectId) {
        return (
            <div className="text-center py-24 space-y-4">
                <Mic className="w-16 h-16 text-slate-700 mx-auto" />
                <h3 className="text-xl font-bold text-white">No Project Selected</h3>
                <p className="text-sm text-slate-400 max-w-md mx-auto">
                    Please select a project from the Projects Hub to launch the Virtual Table Read &amp; Soundstage Studio.
                </p>
            </div>
        );
    }

    return (
        <div className="space-y-6 max-w-6xl mx-auto animate-in fade-in duration-500">
            {loadError && <ApiErrorNotice message={`Unable to load the table read. ${loadError}`} />}

            {/* Header */}
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
                <div>
                    <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full border border-violet-500/20 bg-violet-500/10 text-violet-300 text-xs font-bold uppercase tracking-widest mb-1">
                        <Sparkles className="w-3.5 h-3.5" />
                        <span>Audible Table Read &amp; Soundstage</span>
                    </div>
                    <h2 className="text-4xl font-black tracking-tight text-white">Table Read &amp; Sound Design</h2>
                    <p className="text-slate-400 text-sm">
                        Multi-voice dialogue performance ({audioEngineLabel}) + procedural cinematic score &amp; foley stems
                    </p>
                </div>

                {/* Scene Selector */}
                <div className="flex items-center gap-2 bg-slate-900/60 border border-white/10 p-1.5 rounded-2xl shrink-0">
                    <button
                        onClick={() => setSceneNumber(Math.max(1, sceneNumber - 1))}
                        disabled={sceneNumber <= 1}
                        aria-label="Previous scene"
                        className="p-2 text-slate-400 hover:text-white disabled:opacity-30 rounded-xl hover:bg-white/5"
                    >
                        <SkipBack className="w-4 h-4" />
                    </button>
                    <span className="text-xs font-bold text-white px-2">Scene {sceneNumber} / {totalScenes}</span>
                    <button
                        onClick={() => setSceneNumber(Math.min(totalScenes, sceneNumber + 1))}
                        disabled={sceneNumber >= totalScenes}
                        aria-label="Next scene"
                        className="p-2 text-slate-400 hover:text-white disabled:opacity-30 rounded-xl hover:bg-white/5"
                    >
                        <SkipForward className="w-4 h-4" />
                    </button>
                </div>
            </div>

            {/* Master Playback Console */}
            {readthrough && (
                <div className="glass-morphism rounded-3xl border border-white/10 p-6 bg-slate-900/60 space-y-4 shadow-2xl">
                    <div className="flex flex-wrap items-center justify-between gap-3">
                        <div>
                            <span className="text-[10px] font-black uppercase tracking-widest text-violet-400">Scene Teleprompter</span>
                            <h3 className="text-lg font-bold text-white mt-0.5">{readthrough.heading}</h3>
                        </div>

                        <div className="flex items-center gap-2.5">
                            <button
                                onClick={() => setVoicePlaybackEnabled(prev => !prev)}
                                className={`px-3 py-2.5 rounded-2xl text-xs font-bold border transition-all flex items-center gap-1.5 ${
                                    voicePlaybackEnabled
                                        ? 'bg-emerald-500/15 border-emerald-500/30 text-emerald-300'
                                        : 'bg-slate-800 border-white/10 text-slate-400'
                                }`}
                                title="Toggle audible voice performance during Table Read"
                            >
                                {voicePlaybackEnabled ? <Volume2 className="w-3.5 h-3.5" /> : <VolumeX className="w-3.5 h-3.5" />}
                                <span>{voicePlaybackEnabled ? 'Audio On' : 'Silent Mode'}</span>
                            </button>

                            <button
                                onClick={handlePlayPause}
                                className={`px-6 py-3 rounded-2xl font-bold text-xs transition-all flex items-center gap-2 shadow-lg ${isPlaying
                                    ? 'bg-rose-600 hover:bg-rose-700 text-white shadow-rose-600/30'
                                    : 'bg-indigo-600 hover:bg-indigo-700 text-white shadow-indigo-600/30'
                                    }`}
                            >
                                {isPlaying ? <Square className="w-4 h-4 fill-current" /> : <Play className="w-4 h-4 fill-current" />}
                                <span>{isPlaying ? 'Stop Read' : 'Start Audible Table Read'}</span>
                            </button>
                        </div>
                    </div>

                    <div className="space-y-1.5 pt-2">
                        <div className="w-full bg-slate-950/80 rounded-full h-2 overflow-hidden border border-white/5">
                            <div
                                className="bg-gradient-to-r from-indigo-500 to-violet-500 h-full rounded-full transition-all duration-200"
                                style={{
                                    width: `${readthrough.total_duration > 0 ? Math.min(100, (currentTime / readthrough.total_duration) * 100) : 0}%`
                                }}
                            />
                        </div>
                        <div className="flex items-center justify-between text-[10px] font-mono text-slate-400">
                            <span>{currentTime.toFixed(1)}s</span>
                            <span>{readthrough.total_duration.toFixed(1)}s Total · {readthrough.cues.length} Cues</span>
                        </div>
                    </div>
                </div>
            )}

            {/* Soundstage: Ambient Score & Foley SFX Synthesizer (PROD-03) */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="glass-morphism rounded-3xl border border-indigo-500/20 bg-slate-900/50 p-5 space-y-3">
                    <div className="flex items-center justify-between">
                        <h3 className="text-sm font-black text-white flex items-center gap-2">
                            <Music className="w-4 h-4 text-indigo-400" />
                            <span>Cinematic Score Synthesizer</span>
                        </h3>
                        <span className="text-[10px] font-mono text-indigo-300">44.1 kHz Stereo WAV</span>
                    </div>
                    <div className="flex flex-wrap items-center gap-2">
                        <select
                            aria-label="Score preset"
                            value={selectedScore}
                            onChange={(e) => setSelectedScore(e.target.value)}
                            className="flex-1 bg-slate-950 border border-white/10 rounded-xl px-3 py-2 text-xs text-white"
                        >
                            {(scorePresets.length > 0 ? scorePresets : [
                                { id: 'cinematic_epic', name: 'Cinematic Epic' },
                                { id: 'noir_jazz', name: 'Noir Melancholy' },
                                { id: 'synthwave_thriller', name: 'Cyberpunk Synthwave' },
                                { id: 'orchestral_drama', name: 'Warm Orchestral Drama' },
                                { id: 'horror_ambient', name: 'Horror & Suspense Drone' },
                                { id: 'action_percussion', name: 'Tactical Action Pulse' },
                            ]).map(p => (
                                <option key={p.id} value={p.id}>{p.name}</option>
                            ))}
                        </select>
                        <input
                            aria-label="Score duration in seconds"
                            type="number"
                            min={2}
                            max={60}
                            value={scoreDuration}
                            onChange={(e) => setScoreDuration(Math.max(2, Math.min(60, Number(e.target.value) || 12)))}
                            className="w-16 bg-slate-950 border border-white/10 rounded-xl px-2 py-2 text-xs text-white text-center font-mono"
                            title="Duration in seconds"
                        />
                        <button
                            onClick={handleGenerateScore}
                            disabled={generatingScore}
                            className="px-4 py-2 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-40 text-white rounded-xl text-xs font-bold flex items-center gap-1.5"
                        >
                            {generatingScore ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Music className="w-3.5 h-3.5" />}
                            <span>Synthesize</span>
                        </button>
                    </div>
                    {scoreAudioUrl && (
                        <div className="flex items-center gap-2 pt-1">
                            <audio controls src={scoreAudioUrl} className="w-full h-9" />
                            <a
                                href={scoreAudioUrl}
                                download={`score-${selectedScore}.wav`}
                                className="p-2 rounded-xl bg-white/5 hover:bg-white/10 text-indigo-300"
                                title="Download WAV stem"
                            >
                                <Download className="w-4 h-4" />
                            </a>
                        </div>
                    )}
                </div>

                <div className="glass-morphism rounded-3xl border border-amber-500/20 bg-slate-900/50 p-5 space-y-3">
                    <div className="flex items-center justify-between">
                        <h3 className="text-sm font-black text-white flex items-center gap-2">
                            <Zap className="w-4 h-4 text-amber-400" />
                            <span>Foley &amp; SFX Stems</span>
                        </h3>
                        <span className="text-[10px] font-mono text-amber-300">Procedural DSP</span>
                    </div>
                    <div className="flex flex-wrap items-center gap-2">
                        <select
                            aria-label="Sound effect preset"
                            value={selectedSfx}
                            onChange={(e) => setSelectedSfx(e.target.value)}
                            className="flex-1 bg-slate-950 border border-white/10 rounded-xl px-3 py-2 text-xs text-white"
                        >
                            {(sfxPresets.length > 0 ? sfxPresets : [
                                { id: 'cinematic_boom', name: 'Sub-Bass Cinematic Hit (Braam)' },
                                { id: 'rain_storm', name: 'Thunderstorm & Rain Ambience' },
                                { id: 'gunshot_reverb', name: 'Pistol Shot with Tail Echo' },
                                { id: 'footsteps_corridor', name: 'Paced Leather Footsteps' },
                                { id: 'door_creak', name: 'Heavy Iron Door Creak' },
                            ]).map(p => (
                                <option key={p.id} value={p.id}>{p.name}</option>
                            ))}
                        </select>
                        <button
                            onClick={handleGenerateSfx}
                            disabled={generatingSfx}
                            className="px-4 py-2 bg-amber-700 hover:bg-amber-800 disabled:opacity-40 text-white rounded-xl text-xs font-bold flex items-center gap-1.5"
                        >
                            {generatingSfx ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Zap className="w-3.5 h-3.5" />}
                            <span>Generate SFX</span>
                        </button>
                    </div>
                    {sfxAudioUrl && (
                        <div className="flex items-center gap-2 pt-1">
                            <audio controls src={sfxAudioUrl} className="w-full h-9" />
                            <a
                                href={sfxAudioUrl}
                                download={`sfx-${selectedSfx}.wav`}
                                className="p-2 rounded-xl bg-white/5 hover:bg-white/10 text-amber-300"
                                title="Download WAV stem"
                            >
                                <Download className="w-4 h-4" />
                            </a>
                        </div>
                    )}
                </div>
            </div>

            {/* Teleprompter Cues View */}
            {loading ? (
                <div className="py-24 text-center space-y-3">
                    <Loader2 className="w-8 h-8 text-indigo-500 animate-spin mx-auto" />
                    <p className="text-sm text-slate-400">Loading scene dialogue cues &amp; voice profiles...</p>
                </div>
            ) : readthrough && (
                <div className="glass-morphism rounded-3xl border border-white/5 p-8 bg-slate-900/30 space-y-6 max-h-[550px] overflow-y-auto">
                    {readthrough.cues.map((cue, idx) => {
                        const isActive = activeCueIndex === idx;

                        return (
                            <div
                                key={idx}
                                ref={(el) => (cueRefs.current[idx] = el)}
                                onClick={() => {
                                    activeCueRef.current = idx;
                                    setActiveCueIndex(idx);
                                    setCurrentTime(cue.start_time);
                                }}
                                className={`p-5 rounded-2xl transition-all duration-300 flex items-start justify-between gap-4 cursor-pointer ${isActive
                                    ? 'bg-indigo-600/20 border border-indigo-500/60 shadow-xl shadow-indigo-500/10 translate-x-2'
                                    : 'bg-slate-950/30 border border-white/5 opacity-70 hover:opacity-100'
                                    }`}
                            >
                                <div className="space-y-2 flex-1">
                                    <div className="flex items-center gap-2">
                                        <span className={`text-xs font-black uppercase tracking-wider ${cue.type === 'dialogue' ? 'text-indigo-300' : 'text-slate-500'}`}>
                                            {cue.character}
                                        </span>
                                        <span className={`text-[9px] font-bold uppercase tracking-widest px-2 py-0.5 rounded-full border ${VOICE_BADGES[cue.voice_id] || VOICE_BADGES.alloy}`}>
                                            {cue.voice_id}
                                        </span>
                                        <span className="text-[10px] font-mono text-slate-600">
                                            {cue.start_time}s - {cue.end_time}s
                                        </span>
                                    </div>

                                    <p className={`text-sm leading-relaxed ${cue.type === 'dialogue' ? 'text-white font-serif' : 'text-slate-400 italic'}`}>
                                        {cue.text}
                                    </p>
                                </div>

                                <button
                                    onClick={(e) => {
                                        e.stopPropagation();
                                        handleAuditionLine(cue, idx);
                                    }}
                                    disabled={auditioningIndex === idx}
                                    title="Audition line voice"
                                    className="p-2.5 rounded-xl bg-white/5 hover:bg-white/10 text-slate-300 hover:text-white transition-colors"
                                >
                                    {auditioningIndex === idx ? (
                                        <Loader2 className="w-4 h-4 animate-spin text-indigo-400" />
                                    ) : (
                                        <Volume2 className="w-4 h-4" />
                                    )}
                                </button>
                            </div>
                        );
                    })}
                </div>
            )}
        </div>
    );
};
